# Workload verification — application layer evidence

- date: 2026-12-05 (updated 2026-12-18 for real TLC ingestion and Bronze replay)
- command: `bash compose/verify/compute/verify-workloads.sh` (foundation stack up)
- result: **PASS (14/14)** + chaos drill 15/15

## Covered paths

| Workload | Check | Result |
| :--- | :--- | :--- |
| `CNT-INGEST.CMP-SEEDLOADER` | pinned real TLC download + checksum; 61,003 -> 60,994 normalized batch + stream rows | ✓ |
| `CNT-INGEST.CMP-SEEDLOADER` (replay) | Bronze pickup window -> Kafka with `trip_key` validation | ✓ |
| `CNT-PIPELINES.CMP-BATCH` | Spark 4.1 → UC REST → Bronze Iceberg table (deterministic rebuild) | ✓ |
| `CNT-PIPELINES.CMP-KAPPA` | Spark Structured Streaming: Kafka `trips.raw` → `platform.kappa.trips` via vended credentials | ✓ |
| `CNT-SERVING.CMP-RESTAPI` | PyIceberg REST read → `/trips/summary` returns rows + revenue + distance | ✓ |
| `CNT-SEMANTIC.CMP-SERVICE` | Ossie metric endpoint returns executable SQL | ✓ |
| `CNT-SEMANTIC.CMP-VALIDATOR` | Ossie models validated, bound tables resolved in the catalog | ✓ |
| `CNT-ONTOLOGY.CMP-BUILDER` | SQLite ontology graph built from catalog + semantic models + Git curation manifest | ✓ |
| `CNT-AGENTS.CMP-MONITOR` / `CMP-EVAL` | 3 findings, alert published to Kafka, evaluation scored | ✓ |
| `CNT-TELEMETRY.CMP-COLLECTOR` | OTLP log → Kafka `telemetry.live.logs` | ✓ |
| `CNT-CHAOS.CMP-ROLLER` | UC kill/recover + metadata survives; Kafka kill/recover + log retained; Metabase app DB dump/restore | ✓ |

## Integration notes discovered

1. **`grep -q` under `set -o pipefail`** aborts pipelines via SIGPIPE — verification
   scripts must use `grep -E ... >/dev/null`.
2. **PyIceberg 0.10 drives UC 0.7's REST surface successfully** (unlike iceberg-java
   1.7.1) — serving reads work with static S3 keys + path-style + endpoint config.
3. **Spark 4.1 Kafka connector artifacts**: the main `spark-sql-kafka-0-10` jar
   carries the source; `spark-token-provider-kafka-0-10` carries
   `KafkaConfigUpdater`; both plus `kafka-clients` and `commons-pool2` are
   required on `--jars`.
4. Ossie dataset sources are **fully qualified** (`platform.bronze.trips`) so
   catalog resolution is unambiguous.
5. Bronze loads are **deterministic rebuilds** (drop + create + insert) so
   repeated verification runs do not inflate row counts.
6. Container-written bind mounts need pre-created writable dirs
   (`data/staging`, `data/checkpoints`, `data/kafka`) — uid 185/1000 split.

## Real TLC ingestion and Bronze replay (2026-12-18)

`src/alembic_platform/streaming/ingest/seed_loader.py` now downloads the pinned TLC green May 2024 parquet
with retry/backoff and SHA-256 verification, normalizes real TLC rows to the
trip-event contract, streams real TLC events with registry validation, and
replays selected `bronze.trips` pickup windows onto Kafka through PyIceberg/UC
REST + S3. See [`tlc-ingestion.md`](tlc-ingestion.md) for the pinned dataset
table, normalization rules, replay commands and verification results. The
synthetic stand-in remains available explicitly via `--source synthetic`.

## D4 state

The verified entities and relationships are `active` with
`@arch-id`/`@arch-rel` annotations (`src/alembic_platform/core/traceability.py`, app docstrings,
compose IaC), `Test_REL_*` markers (`tests/compute/test_workloads.py`) and plan_refs
pointing here. Unbuilt workloads (lambda speed layer, registry enforcement,
DLQ consumer, reconciliation, maintenance, replay, agents against the Model
Gateway, Grafana, Dagster, IDP) remain `planned` and keep their tickets in
`docs/planning/tickets.md`.
