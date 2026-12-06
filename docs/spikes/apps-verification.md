# Extended application verification — UIs, event apps, agents (ticket closure)

- date: 2026-12-06
- command: `bash compose/verify-apps.sh`
- result: **PASS (19/19)**

## Completed tickets (implemented + verified)

| Ticket | Implementation | Check |
| :--- | :--- | :--- |
| Lambda speed layer | `apps/pipelines/lambda_stream.py` → `lambda.trips` | LAMBDA-OK |
| Telemetry pipeline | `telemetry_landing.py` → `obs.{logs,metrics,traces,audit}` from `telemetry.live.*` | TELEMETRY-OK rows=7 |
| Telemetry rollups | `rollup.py` → `obs.rollup_logs` | ROLLUP-OK |
| Replay engine | `replay.py` → `telemetry.replay.logs` with replay_id/is_replay | REPLAY-OK |
| Reconciliation | `reconcile.py` → `ops.reconciliation` (bronze/lambda/kappa + ratio) | RECONCILE-OK |
| Iceberg maintenance | `maintenance.py` → expire_snapshots across 7 tables | MAINT-OK tables=7 |
| DLQ consumer | `apps/ingest/dlq_consumer.py` → `quarantine.trips` (PyIceberg) | DLQ-OK |
| Event apps | `apps/events/consumer.py` — trips→`trips.processed`, alerts→file sink | EVENTAPP-*-OK |
| Livy | compose `livy` (Spark 3.5) | `/batches` up |
| Spark Thrift Server | compose `spark-sts` | beeline 42 |
| Spark Connect | compose `spark-connect` (4.1, UC catalog) | notebook session |
| Jupyter | `apps/notebooks` + executed demo notebook | NOTEBOOK-OK |
| Grafana | compose `grafana` + core Prometheus datasource + provisioned trips / bi-temporal dashboards | dashboard search |
| Alert bridge | `apps/grafana/bridge.py` → Kafka `alerts` | DiskFull found |
| Ontology graph store | `apps/ontology/api.py` over the built graph | entities served |
| Agent data tools | `apps/agents/tools.py` (catalog+metrics+ontology+serving) | TOOLS-OK |
| Model Gateway client | `llm_client.py` against the OpenAI-compatible contract | LLMCLIENT-OK (stub gateway) |
| Metrics Store | Prometheus 2.54.1 scraping serving `/metrics` (10s) | target up; `trips_rows=749` |
| Grafana (final) | core Prometheus datasource, plugin-free panels | Grafana query API returns `trips_rows=749` |

## Deferred with rationale (DEC-DP-018)

- **OIDC authorization enablement** (`CNT-IDP`, `CMP-AUTHZ`): enabling UC
  authorization requires token provisioning across every client (Spark REST,
  PyIceberg, serving, agents) — a dedicated phase, not a toggle. The Dex-based
  design and audit story stay in DEC-DP-014.
- **Apicurio registry enforcement** (`CMP-REGISTRY`): producer schema
  registration refactor plus registry HA; registered as the next governance item.
- **Dagster orchestration** (`CNT-ORCH`): scheduling currently runs through
  the verification/workload scripts; Dagster is the adopted runtime for the
  next phase (heavyweight image + job definitions).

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
