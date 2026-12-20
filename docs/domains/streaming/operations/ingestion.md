# TLC ingestion and Bronze replay

The ingestion image (`data-platform/ingest:latest`) downloads real NYC TLC
monthly parquet data, normalizes it to the trip-event contract, writes the batch
staging parquet and streams verified events to Kafka.

## Download a pinned dataset

```bash
docker run --rm --network data-platform_default \
  -v "$PWD/data/staging:/data" \
  data-platform/ingest:latest --mode download --dataset green --month 2024-05
```

The default reference dataset is **green taxi May 2024** (1.45 MB, 61,003 real
TLC rows). Downloads check the pinned SHA-256 and retry with exponential
backoff. The cache is `data/staging/tlc/`.

## Batch parquet for Bronze

```bash
docker run --rm --network data-platform_default \
  -v "$PWD/data/staging:/data" \
  data-platform/ingest:latest --mode batch \
  --dataset green --month 2024-05 --out /data/bronze-trips.parquet
```

This writes 60,994 contract-valid normalized rows for the Spark Bronze load
(`src/alembic_platform/compute/pipelines/bronze_load.py`). Rows outside the dataset month or invalid for
the event contract are filtered and counted in the `BATCH-OK` output.

## Stream real TLC events

```bash
docker run --rm --network data-platform_default \
  -v "$PWD/data/staging:/data" \
  -e SCHEMA_REGISTRY_URL=http://registry:8080 \
  data-platform/ingest:latest --mode stream \
  --source tlc --count 100 --rate 20 --topic trips.raw
```

`--source synthetic` is an explicit deterministic fallback for offline tests.
Real stream payloads are validated against Apicurio and invalid records go to
`trips.dlq`.

## Replay a Bronze window onto Kafka

Bronze is the durable log (DEC-DP-010). Replay reads `platform.bronze.trips`
through PyIceberg/Unity Catalog REST + S3 with the read-only service token:

```bash
docker run --rm --network data-platform_default \
  -v "$PWD/data/staging:/data" \
  -v "$PWD/data/uc-tokens:/tokens:ro" \
  -e UC_TOKEN_FILE=/tokens/serving.token \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e UC_CATALOG=platform -e S3_ENDPOINT=http://lakehouse:9000 \
  -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD -e AWS_REGION \
  data-platform/ingest:latest --mode replay \
  --from-time 2024-05-01T00:00:00 --to-time 2024-05-01T01:00:00 \
  --count 20 --topic trips.raw --rate 20
```

The pickup window is inclusive of `--from-time` and exclusive of `--to-time`.
Omit `--count` for the default 1000 rows, or pass `--count 0` for all matched
rows. Use a dedicated topic (for example `trips.replay.verify`) when you do not
want replayed trips to join the live `trips.raw` stream.

## Verification

```bash
cd compose
bash compose/verify/compute/verify-workloads.sh
bash compose/verify/streaming/verify-registry.sh
```

See [`../../spikes/tlc-ingestion.md`](../../../evidence/tlc-ingestion.md) for the
pinned dataset table, normalization rules and limits.

## Zava PostgreSQL to Bronze ingestion

The platform-owned Dagster job `zava_bronze_ingestion` ingests a governed
PostgreSQL source schema into Iceberg Bronze tables. It is triggered by the
control-plane `POST /api/v1/workspaces/{workspaceId}/assets/{assetId}/ingestion-runs`
endpoint (pipeline asset job name `zava_bronze_ingestion`) or scheduled at
02:00 UTC.

- Source credentials come from `secret://control-plane/zava/postgres` resolved
  through the KeyVault broker using the `svc-platform` OIDC service token; no
  secret values are logged.
- The refactored `src/alembic_platform/streaming/ingest/zava_bronze.py` script
  discovers non-vector/embedding base tables in the `retail` schema and
  overwrites `platform.zava_bronze.<table>` Iceberg tables with raw source
  columns plus `_source_table`, `_source_system`, `_ingested_at` and
  `_ingestion_run_id`.
- Evidence: [`../../evidence/zava-bronze-ingestion.md`](../../../evidence/zava-bronze-ingestion.md).

## Zava Silver and Gold transformations

Platform-owned Dagster jobs `zava_silver_transformation` (02:15 UTC) and
`zava_gold_transformation` (02:30 UTC) run `zava_transformations.py` in the
ingest image:

- Silver validates/conforms Bronze into `platform.zava_silver.<subject>` with
  preserved source identifiers, coalesced discounts, flagged future orders,
  `dates`, `product_categories`, and `dq_results`.
- Gold builds `fact_sales`, `fact_orders`, `fact_inventory`, `dim_*`,
  `sales_by_*`, `inventory_summary`, `metrics_overview` and `dq_results` in
  `platform.zava_gold`.
- The control-plane Workspace **Transformations** dialog calls
  `POST /api/v1/workspaces/{workspaceId}/transformations` (`target= silver|gold`)
  and records durable transformation run history with rationale, initiator and
  audit; see[`../../evidence/zava-silver-gold-transformations.md`](../../../evidence/zava-silver-gold-transformations.md).
