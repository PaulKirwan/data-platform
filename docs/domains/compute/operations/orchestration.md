# Orchestration with Dagster

Dagster schedules the batch and maintenance jobs that were previously driven
by verification scripts. The webserver is at <http://127.0.0.1:13002>; the
daemon executes schedules and runs.

## Start

```bash
cd compose
docker compose --profile apps --profile compute up -d dagster dagster-daemon
bash compose/verify/compute/verify-orchestration.sh
```

Dagster state (SQLite runs, schedules and event logs) is bind-mounted at
`data/orch/`; telemetry is disabled in `iac/compute/dagster/dagster.yaml`.

## Jobs

| Job | What it runs | Runtime |
| :--- | :--- | :--- |
| `smoke_job` | one-shot container through the Docker socket | seconds |
| `export_job` | Gold Export Publisher in the serving container | seconds |
| `reconcile_job` | three-way reconciliation Spark job | ~30–60 s |
| `maintenance_job` | Iceberg maintenance Spark job | ~15–30 s |
| `ontology_rebuild_job` | authenticated `POST /rebuild` to the ontology API | seconds |
| `zava_bronze_ingestion` | PostgreSQL source tables → `platform.zava_bronze.<table>` Iceberg with ingestion metadata | seconds–minutes |
| `zava_silver_transformation` | Bronze → Silver cleansing, lookups, `dates`, DQ results in `platform.zava_silver` | seconds |
| `zava_gold_transformation` | Silver → Gold facts/dimensions, metric tables and DQ results in `platform.zava_gold` | seconds |
| `daily_platform` | exports → reconcile → maintenance → ontology rebuild | minutes |

`daily_platform_schedule` and `zava_bronze_ingestion_schedule` run at **02:00
UTC**; `zava_silver_transformation_schedule` at 02:15 UTC and
`zava_gold_transformation_schedule` at 02:30 UTC every day. The daemon must be running for schedules to fire. Jobs can
also be launched through the Portal control plane or the control-plane UI
pipeline ingestion trigger; see [`control-plane.md`](../../delivery/guides/control-plane.md).

## Run a job manually

```bash
docker exec -w /opt/dagster/app data-platform-dagster-1 \
  dagster job execute -f definitions.py -j export_job
```

The jobs call the running compose services instead of duplicating their
runtime dependencies:

- `export_job` executes `src/alembic_platform/compute/pipelines/exports.py` in `data-platform-serving-1`.
- The Spark jobs submit to `data-platform-spark-connect-1`, which mounts
  `src/alembic_platform/compute/pipelines/` and the Iceberg jars.
- `smoke_job` proves the Docker socket path with a one-shot container.
- `zava_silver_transformation` and `zava_gold_transformation` run the
  platform transformation script through the ingest image; the control-plane
  **Transformations** dialog triggers both with durable run history, rationale
  and audit.
- `zava_bronze_ingestion` resolves `secret://control-plane/zava/postgres`
  through the KeyVault broker with a `svc-platform` OIDC token and launches a
  one-shot `data-platform/ingest:latest` container that copies the configured
  PostgreSQL schema's non-vector base tables into `platform.zava_bronze` with
  `_source_table`, `_source_system`, `_ingested_at` and `_ingestion_run_id`
  columns. The job code is platform-owned and versioned; the control-plane UI
  authors pipeline assets that reference registered job names.

## Security and limits

The Dagster container mounts `/var/run/docker.sock`, so it can control the
local Docker daemon. That is acceptable only on the loopback reference host;
do not expose port 13002 or the socket beyond it. The webserver has no
authentication of its own; the Portal control plane authenticates Dex bearer
tokens before launching jobs. The ontology rebuild endpoint requires an
operator token and is called by Dagster with the platform service identity.

Dagster does not replace the verification scripts; it orchestrates the same
commands and records runs, retries and schedule state.
