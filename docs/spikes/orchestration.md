# Dagster orchestration verification

- date: 2026-12-12
- Dagster: **1.13.33** (`dagster` + `dagster-webserver`)
- Webserver: <http://127.0.0.1:13002>
- State: `data/orch/` (SQLite, bind-mounted)
- Verification: `bash compose/verify-orchestration.sh` → **4 passed, 0 failed**

## Jobs verified

| Job | Evidence |
| :--- | :--- |
| `smoke_job` | one-shot `postgres:16.9` container through the Docker socket; `RUN_SUCCESS` |
| `export_job` | `EXPORTS-OK rows=3 vendors=[1, 2, 4]`; `RUN_SUCCESS` |
| `reconcile_job` | `RECONCILE-OK bronze=500 lambda=3292 kappa=3232 flink=7830`; `RUN_SUCCESS` |
| `maintenance_job` | `MAINT-OK tables=7`; `RUN_SUCCESS` |
| `daily_platform` | exports → reconcile → maintenance; schedule registered |

`daily_platform_schedule` is a cron schedule (`0 2 * * *`, UTC) executed by
`dagster-daemon`.

## Design

The Dagster image is built from `apps/orchestration/Dockerfile` and mounts the
Docker socket. Jobs call the already-running compose services:

- exports run inside `data-platform-serving-1`, which already has PyIceberg,
  S3 credentials and `apps/pipelines/`;
- Spark jobs run inside `data-platform-spark-connect-1`, which now mounts
  `apps/pipelines/` and the Iceberg jars, with `UC_CATALOG=platform`;
- the smoke job launches a disposable container, proving the socket path.

Dagster metadata uses SQLite under `data/orch/`, which is part of the
durable-state inventory. Telemetry is disabled in `iac/dagster/dagster.yaml`.

## Limits

- The webserver has no authentication and the container has Docker socket
  access; keep both loopback-only. This is the same pre-IdP posture as the
  rest of the reference stack.
- The jobs assume the compose project name `data-platform`; override
  `SPARK_CONTAINER`/`SERVING_CONTAINER` if you rename it.
- Dagster orchestrates the existing jobs; it does not replace their Spark or
  Python dependencies.
