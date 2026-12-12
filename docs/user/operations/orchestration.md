# Orchestration with Dagster

Dagster schedules the batch and maintenance jobs that were previously driven
by verification scripts. The webserver is at <http://127.0.0.1:13002>; the
daemon executes schedules and runs.

## Start

```bash
cd compose
docker compose --profile apps --profile compute up -d dagster dagster-daemon
bash verify-orchestration.sh
```

Dagster state (SQLite runs, schedules and event logs) is bind-mounted at
`data/orch/`; telemetry is disabled in `iac/dagster/dagster.yaml`.

## Jobs

| Job | What it runs | Runtime |
| :--- | :--- | :--- |
| `smoke_job` | one-shot container through the Docker socket | seconds |
| `export_job` | Gold Export Publisher in the serving container | seconds |
| `reconcile_job` | three-way reconciliation Spark job | ~30–60 s |
| `maintenance_job` | Iceberg maintenance Spark job | ~15–30 s |
| `daily_platform` | exports → reconcile → maintenance | minutes |

`daily_platform_schedule` runs at **02:00 UTC** every day. The daemon must be
running for schedules to fire.

## Run a job manually

```bash
docker exec -w /opt/dagster/app data-platform-dagster-1 \
  dagster job execute -f definitions.py -j export_job
```

The jobs call the running compose services instead of duplicating their
runtime dependencies:

- `export_job` executes `apps/pipelines/exports.py` in `data-platform-serving-1`.
- The Spark jobs submit to `data-platform-spark-connect-1`, which mounts
  `apps/pipelines/` and the Iceberg jars.
- `smoke_job` proves the Docker socket path with a one-shot container.

## Security and limits

The Dagster container mounts `/var/run/docker.sock`, so it can control the
local Docker daemon. That is acceptable only on the loopback reference host;
do not expose port 13002 or the socket beyond it. The webserver has no
authentication in the reference phase. Authentication and per-user
authorization follow the IdP/UC-authorization migration
(`docs/spikes/governance.md`).

Dagster does not replace the verification scripts; it orchestrates the same
commands and records runs, retries and schedule state.
