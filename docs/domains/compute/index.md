# Compute & Query

Spark 4.1 (batch/streaming, Spark Connect, Spark Thrift Server), Spark 3.5
(Livy and Kyuubi shared engines), Trino and Flink give different access paths
to the same governed catalog. Kyuubi on `127.0.0.1:10009` is the primary
multi-tenant SQL gateway.

## Guides and operations

- [Kyuubi SQL gateway](guides/kyuubi.md) — connection settings, first queries,
  read-only discipline and the experimental Flink SQL session.
- [Query cookbook](guides/cookbook.md) — inventory, vendor revenue, freshness,
  reconciliation, BI exports, telemetry, quarantine and bi-temporal queries.
- [Orchestration with Dagster](operations/orchestration.md) — jobs, schedules,
  manual runs and security limits.
- JupyterLab: `127.0.0.1:8888` (token `platform`); example notebooks live under
  `src/alembic_platform/compute/notebooks/`.

## Verification

- `compose/verify/compute/verify-workloads.sh` covers the Spark and local
  compute paths; `compose/verify/compute/verify-orchestration.sh` verifies
  Dagster webserver, Docker socket and jobs.

## Architecture

- [Spark Compute](../../architecture/L3-spark.md) ·
  [Kyuubi](../../architecture/L3-kyuubi.md) ·
  [Trino](../../architecture/L3-trino.md) ·
  [Flink](../../architecture/L3-flink.md) ·
  [Data Pipelines](../../architecture/L3-pipelines.md)
