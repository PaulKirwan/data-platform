# Extended application verification — UIs, event apps, agents (ticket closure)

- date: 2026-12-15 (updated 2026-12-18)
- command: `bash compose/verify/serving/verify-apps.sh`
- result: **PASS (83/83)**

## Completed tickets (implemented + verified)

| Ticket | Implementation | Check |
| :--- | :--- | :--- |
| Lambda speed layer | `src/alembic_platform/compute/pipelines/lambda_stream.py` → `lambda.trips` | LAMBDA-OK |
| Telemetry pipeline | `telemetry_landing.py` → `obs.{logs,metrics,traces,audit}` from `telemetry.live.*` | TELEMETRY-OK rows=7 |
| Telemetry rollups | `rollup.py` → `obs.rollup_logs` | ROLLUP-OK |
| Replay engine | `replay.py` → `telemetry.replay.logs` with replay_id/is_replay | REPLAY-OK |
| Reconciliation | `reconcile.py` → `ops.reconciliation` (bronze/lambda/kappa + ratio) | RECONCILE-OK |
| Iceberg maintenance | `maintenance.py` → expire_snapshots across 7 tables | MAINT-OK tables=7 |
| DLQ consumer | `src/alembic_platform/streaming/ingest/dlq_consumer.py` → `quarantine.trips` (PyIceberg) | DLQ-OK |
| Event apps | `src/alembic_platform/streaming/events/consumer.py` — trips→`trips.processed`, alerts→file sink | EVENTAPP-*-OK |
| Livy | compose `livy` (Spark 3.5) | `/batches` up |
| Spark Thrift Server | compose `spark-sts` (Spark 4.1, UC catalog) | beeline 42 + governed `unity.kappa.trips` read + semantic `engine=spark-thrift` metric |
| Kyuubi Flink SQL front | Kyuubi `FLINK_SQL` session (shared Flink 1.19.2 local engine) | beeline 42 via Flink engine |
| Spark Connect | compose `spark-connect` (4.1, UC catalog) | notebook session |
| Jupyter | `src/alembic_platform/compute/notebooks` + executed demo notebook | NOTEBOOK-OK |
| Grafana | compose `grafana` + core Prometheus datasource + provisioned trips / bi-temporal dashboards | dashboard search |
| Alert bridge | `src/alembic_platform/observability/grafana/bridge.py` → Kafka `alerts` | DiskFull found |
| Grafana alert rule | provisioned `platform-alert-bridge-probe` contact point/policy/rule | Grafana API firing + Kafka probe message |
| Ontology graph store | `src/alembic_platform/semantics/ontology/api.py` over the built graph | entities served |
| Agent data tools | `src/alembic_platform/agents/tools.py` (docs-MCP grounding, catalog/metrics/ontology/serving, read-only Spark SQL as `svc-agents`) | DOCS-MCP-OK, TOOLS-OK, TOOLS-SPARK-SQL-OK |
| Agent evaluation | `src/alembic_platform/agents/evaluate.py` consumes alerts findings and reads UC `obs.audit` telemetry | EVAL-OK |
| Model Gateway client | `llm_client.py` against the OpenAI-compatible contract | LLMCLIENT-OK (stub gateway) |
| Metrics Store | Prometheus 2.54.1 scraping serving `/metrics` (10s) | target up; `trips_rows=749` |
| Grafana (final) | core Prometheus datasource, plugin-free panels | Grafana query API returns `trips_rows=749` |
| OpenLineage / Marquez | compose `marquez-db`, `marquez`, `marquez-web`; Spark 4.1 OpenLineage listener + `src/alembic_platform/compute/pipelines/lineage_probe.py` | Marquez API/UI healthy; completed run with dataset output |
| Supabase backend | compose `supabase-*` stack (PostgreSQL 17, Envoy, GoTrue, PostgREST, Storage/imgproxy, Realtime, Edge Runtime, Studio/meta, Supavisor) | gateway/Auth health, catalog mirror + anon REST read, Auth signup session, Studio basic auth, Storage round-trip, Edge Function, Realtime health, Supavisor `SELECT 1` |
| BaaS web app | compose `webapp` (nginx static SPA + runtime `config.js`) and `src/alembic_platform/serving/webapp/smoke.mjs` | page serves, runtime anon-key config injected, client signup/signin/anon+auth catalog/hello flow, portal link |

## Deferred with rationale (DEC-DP-018)

- **OIDC authorization enablement** (`CNT-IDP`, `CMP-AUTHZ`): **enabled**
  2026-12-13 with per-service Dex/UC identities (`docs/evidence/governance.md`).
  Remaining governance work is per-person context propagation (DEC-DP-014).

The registry increment is enabled: Apicurio Registry 2.6.13 enforces the
trip-event JSON Schema for producers (`docs/evidence/registry.md`). Dagster
orchestration is active (`docs/evidence/orchestration.md`).

## Grafana datasource decision

The Infinity plugin failed to render in the browser twice (v4.1.8 shipped no
frontend module for Grafana 11.3; the pinned v3.4.1 queried fine server-side
but panels stayed empty client-side). Dashboards now use the **core
Prometheus datasource** backed by a Prometheus container scraping the serving
API's `/metrics` — no plugin frontend dependencies. Modeled as `CNT-METRICS`
with `REL-METRICS-SERVING-01` and `REL-GRAFANA-METRICS-01` (commit `89da831`).

## Integration notes

- Spark Connect client needs `grpcio`, `grpcio-status`, `zstandard`,
  `googleapis-common-protos`, `pandas>=2.2` beyond pyspark.
- `ALTER TABLE ... EXECUTE` is not parsed on Spark 4.1; the Iceberg `CALL`
  procedures work once `IcebergSparkSessionExtensions` is registered.
- `toTable()` starts a streaming query — calling `.start()` after it fails.
- Host port 3000 was occupied outside Docker → Grafana maps to 13000.
- Compose profiles: Jupyter depends on a compute-profile service, so
  `--profile apps --profile compute` must be used together.
- OpenLineage verification requires `openlineage-spark_2.13-1.56.0.jar` in
  `iac/spike/jars/` (see `iac/spike/README.md`); the probe job asserts a
  completed Marquez run with a dataset output.
- Supabase Supavisor requires a tenant-suffixed user such as
  `pgbouncer.data-platform`; the gateway routes REST/Auth/Storage/Realtime/
  Functions and Studio at `127.0.0.1:54321`. See
  `docs/evidence/lineage-supabase.md`.
