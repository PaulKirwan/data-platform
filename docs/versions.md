# Version Matrix — Open Standards Data Platform

Pinned versions for the reference implementation. **Status: pending the
pre-build integration spike (DEC-DP-013)** — treat every row as provisional
until the spike has run. The spike must verify a UC + PostgreSQL + MinIO +
Spark round-trip with vended credentials before any component is treated as
buildable.

| Component | Provisional version | Notes / constraints |
| :--- | :--- | :--- |
| Apache Iceberg | 1.7.x runtime | the table format version must match the Spark 3.5 runtime and the UC catalog support matrix; pinned at spike |
| Apache Ossie | 0.3.x (incubating spec) | semantic model spec; converter versions tracked with the spec |
| Apache Kafka | 3.9.x (KRaft) | finite per-topic retention; log dirs on bind mounts |
| Apicurio Registry | 2.6.x | Apache-2.0 schema registry (chosen over Confluent SR for licensing) |
| Apache Spark | 3.5.x | required by Livy 0.9.x pairing; runtime + Connect + Thrift Server |
| Apache Livy | 0.9.0 | pairs with Spark 3.x; Spark 4 support only in master |
| Unity Catalog OSS | 0.7.x | local setup uses PostgreSQL metastore; **credential vending against local MinIO has open upstream issue unitycatalog#844 — spike first** |
| PostgreSQL | 16.9 | UC catalog metastore; data on bind mount |
| MinIO | replaced by **`pgsty/silo:RELEASE.2026-10-26T00-00-00Z`** (pinned) | MinIO community images were removed from Docker Hub (Sept 2026) and quay.io refuses anonymous pulls; the community edition is source-only/archived. Silo is a maintained MinIO fork: same S3 API, `MINIO_*` env contract, `mc` client, `/minio/health/live` and on-disk format. This is the spike-verified pin. |
| Dagster | 1.8.x | orchestrator for batch, rollups, maintenance, replay, reconciliation |
| OpenTelemetry Collector | pin: exact version recorded at the spike (0.1xx line) | redaction processor + persistent file buffer |
| Grafana | 11.x | Infinity datasource plugin; webhook-to-Kafka alert bridge |
| JupyterLab | 4.x | with Spark Connect client |
| Dex | 2.39.x | OIDC provider; prerequisite for UC authorization (DEC-DP-014) |
| Python | 3.11.x | apps, pipelines tooling, ontology, agents |

## Known integration risks (spike checklist)

1. UC ↔ PostgreSQL metastore round-trip (documented path, low risk).
2. UC credential vending against MinIO (unitycatalog#844) — this is the
   blocking risk; if unresolved, fall back to static S3 credentials for the
   reference phase and keep vendored credentials as the upgrade path.
3. Livy 0.9.0 ↔ Spark 3.5.x job submission with Iceberg/UC catalog config.
4. Spark Thrift Server serving JDBC with the UC catalog configured.
5. Structured Streaming checkpoint recovery from bind-mounted dirs after a
   container crash (chaos drill dependency).
