# Real TLC ingestion and Bronze replay

- date: 2026-12-18
- scope: `REL-TLC-INGEST-01`, `REL-INGEST-LAKEHOUSE-03`,
  `CNT-INGEST.CMP-SEEDLOADER`
- loader: `src/alembic_platform/streaming/ingest/seed_loader.py` (image `data-platform/ingest:latest`)
- verification: `compose/verify/compute/verify-workloads.sh`, `tests/streaming/test_ingest.py`

## Pinned TLC datasets

`src/alembic_platform/streaming/ingest/tlc_datasets.json` is the version-pinned catalog. The reference
dataset is **NYC TLC green taxi May 2024** — real public trip records, 1.45 MB
and 61,003 rows, small enough for repeatable local verification:

| Field | Value |
| :--- | :--- |
| Dataset / month | `green` / `2024-05` |
| URL | `https://d37ci6vzurychx.cloudfront.net/trip-data/green_tripdata_2024-05.parquet` |
| Bytes | `1453912` |
| SHA-256 | `aa8b1965ed36f0bda1b342930d5e6f5a89f8fe56d0c6c6d77d9c156b408aa0ea` |
| Source rows | `61003` |
| Contract rows | `60994` (9 non-May pickups filtered) |

`yellow` / `2024-05` is also pinned (60 MB, 3.7M rows) for teams that need
yellow-taxi volume; the loader filters vendor IDs outside the event contract.
The download cache lives under `data/staging/tlc/` (`TLC_CACHE_DIR=/data/tlc`
in compose), is git-ignored, and is checksum-verified on every reuse.

## Download behavior

`--mode download` resolves the pinned entry and:

1. reuses the cached file only when its SHA-256 matches the pin;
2. downloads over HTTPS with up to four attempts and exponential backoff
   (`0.5s`, `1s`, `2s`);
3. verifies both the exact byte count and SHA-256 before atomically replacing
   the cache file;
4. emits OTLP logs/metrics/traces and prints
   `TLC-DOWNLOAD-OK dataset=... month=... bytes=... sha256=... cached=...`.

## Normalization to the trip-event contract

`read_tlc_parquet` maps the TLC source columns (`VendorID`, `tpep_*` or
`lpep_*` timestamps, `PULocationID`, `DOLocationID`, `passenger_count`,
`trip_distance`, `fare_amount`) to the checked-in `trip_event.schema.json`:

- keep pickups inside the pinned dataset month (`[start, end)`);
- require `dropoff_datetime >= pickup_datetime`;
- `vendor_id` in `1, 2, 4`; locations in `1..265`; passenger count `0..9`
  (TLC `NULL` passenger counts normalize to `0`); non-negative finite distance;
  finite fare;
- derive `trip_key = <vendor_id>-<pickup_datetime>-<pickup_location_id>`;
- sort deterministically by pickup time, key, dropoff, fare and distance.

Rows filtered out are counted in the loader output (`source_rows`, `rows`,
`filtered`). The synthetic stand-in is retained only as an explicit
`--source synthetic` mode for offline deterministic tests.

## Modes

| Mode | What it does |
| :--- | :--- |
| `download` | fetch + checksum-verify the pinned parquet into `TLC_CACHE_DIR` |
| `batch --source tlc` | normalize the real dataset (all rows by default) and write `/data/bronze-trips.parquet` for `src/alembic_platform/compute/pipelines/bronze_load.py` |
| `stream --source tlc` | normalize real rows and produce validated JSON trip events to Kafka `trips.raw` (synthetic stand-in available via `--source synthetic`) |
| `replay` | read `platform.bronze.trips` through PyIceberg + Unity Catalog REST + S3 with a read-only token, filter pickup window `[from-time, to-time)`, and re-stream to Kafka |

`batch` defaults to all contract rows; `stream` and `replay` default to 1000
rows and support `--count 0` for all matched rows. `--rate` controls events per
second. Streaming validates each payload with the registry schema when
`SCHEMA_REGISTRY_URL` is set and routes invalid events to `trips.dlq`.

## Bronze replay (`REL-INGEST-LAKEHOUSE-03`)

The replay path implements the DEC-DP-010 hybrid log strategy: Bronze Iceberg is
the durable event log, so any pickup-time window can be rebuilt onto Kafka.

```bash
# Rebuild the first hour of May 2024 from Bronze onto a dedicated topic
docker run --rm --network data-platform_default \
  -v "$PWD/data/uc-tokens:/tokens:ro" \
  -e UC_TOKEN_FILE=/tokens/serving.token \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e UC_CATALOG=platform -e S3_ENDPOINT=http://lakehouse:9000 \
  -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD -e AWS_REGION \
  data-platform/ingest:latest --mode replay \
  --from-time 2024-05-01T00:00:00 --to-time 2024-05-01T01:00:00 \
  --topic trips.raw --rate 20
```

The replay uses the read-only `svc-serving` UC token (`/tokens/serving.token`),
not a write credential. Window semantics are pickup-time inclusive start,
exclusive end; timestamps are compared against the stored timestamp wall clock.
Output markers include `REPLAY-OK produced=.../... rejected=... rows_matched=...
window_from=... window_to=...`.

## Verification

| Check | Result |
| :--- | :--- |
| Download/checksum + normalization + Bronze window unit tests (`tests/streaming/test_ingest.py`) | 5 passed |
| `compose/verify/compute/verify-workloads.sh` | **14 passed, 0 failed** |
| Real dataset batch | 61,003 source rows -> 60,994 contract rows in Bronze |
| Bronze replay | 20/20 rows re-streamed from `2024-05-01T00:00:00..01:00:00`; event timestamp and `trip_key` match |
| `compose/verify/streaming/verify-registry.sh` | **5 passed, 0 failed** (real TLC stream validated against Apicurio) |
| `compose/verify/serving/verify-apps.sh` | **64 passed, 0 failed** (real-TLC stream/cache + >=2 vendor BI export) |
| `compose/verify/docs/verify-docs.sh` | **12 passed, 0 failed** |

Evidence commands are run from `compose/`. The full `compose/verify/compute/verify-workloads.sh` also
loads Bronze through Spark, streams Kafka → Iceberg (kappa), runs serving,
semantic, ontology, agents, OTel and chaos checks.

## Limits

- Only the pinned green/yellow May 2024 datasets are in the catalog; adding a
  month requires adding its URL, byte count and SHA-256 to `tlc_datasets.json`.
- The loader normalizes to the existing single trip-event contract; TLC columns
  not in the contract (fare extras, payment type, trip type) are not retained.
- Replay reads through PyIceberg and scans the current Bronze snapshot before
  applying the pickup window; on a laptop-scale table this is intentional and
  simple. A larger deployment would push the filter down to the scan.
- `--source synthetic` remains available for deterministic offline tests; the
  reference batch/stream paths default to real TLC data.
