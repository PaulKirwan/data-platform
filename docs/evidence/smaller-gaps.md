# Smaller platform gaps — alerting, ontology curation, Flink front and Spark Thrift

- date: 2026-12-18
- scope: `REL-GRAFANA-GRAFANA-01`, `REL-ENG-ONTOLOGY-01`,
  `REL-KYUUBI-FLINK-01`, `REL-SEMANTIC-SPARK-01`
- verification: `compose/verify/serving/verify-apps.sh`, `compose/verify/compute/verify-workloads.sh`,
  `tests/semantics/test_ontology_curation.py`, `compose/verify/docs/verify-docs.sh`

## 1. Grafana alert rule -> webhook bridge -> Kafka

Grafana 11.3 file provisioning now defines the complete alerting path under
`src/alembic_platform/observability/grafana/provisioning/alerting/`:

- `contact-points.yaml`: webhook contact point `platform-alert-bridge`
  (`uid: platform-alert-bridge-webhook`) posting to
  `http://alert-bridge:8003/grafana/alerts`;
- `policies.yaml`: default notification policy routing alerts to
  `platform-alert-bridge` (`group_wait: 5s`);
- `alert-rules.yaml`: folder `Platform`, group `platform-alerting` (10s
  evaluation interval), rule `platform-alert-bridge-probe` querying the
  `CuratedData` Prometheus datasource with `vector(1)`, reducing last value and
  thresholding `> 0`. It is an explicitly named **reference probe** because the
  laptop stack is healthy; it verifies the real Grafana -> webhook -> bridge ->
  Kafka alert path end to end.

Verified live: the rule is provisioned, Grafana reports it firing
(`/api/alertmanager/grafana/api/v2/alerts`), the bridge receives the POST and
publishes the payload onto Kafka `alerts`. The direct bridge POST (`DiskFull`)
check remains as a bridge unit check.

## 2. Manual ontology curation surface

`src/alembic_platform/semantics/ontology/curation.yaml` is the Git-reviewed manual curation manifest
(`version: "1.0"`, `entities` and `relations`). The builder:

- validates required fields and unique curated entity IDs;
- derives catalog and semantic entities/relations as before;
- merges curated entities and relations, validating that every curated
  relation endpoint exists in the combined graph;
- deduplicates relations and stores the result in SQLite.

Seed content adds `process:kappa-comparison`, its `compares` edges to Bronze,
Spark kappa and Flink kappa, `table:platform.kappa.trips --replayed_from-->
table:platform.bronze.trips`, and
`dataset:trips_analytics.trips_batch --compared_with--> dataset:trips_analytics.trips`.
The API exposes `GET /curation` read-only so agents/operators can inspect the
manual manifest; changes go through Git and `/rebuild` (or
`ontology_rebuild_job`) republishes the graph.

## 3. Experimental Kyuubi Flink SQL front

`compose` populates a shared `flink-dist` volume from
`flink:1.19.2-scala_2.12-java17` via the one-shot `flink-dist-init` service and
mounts it read-only into the Kyuubi container at `/opt/flink` (`FLINK_HOME`,
`FLINK_CONF_DIR`, Hadoop client classpath). The Kyuubi entrypoint writes a
writable config directory adding `flink.execution.target=local` for the
Flink SQL engine. A Kyuubi JDBC session with
`?kyuubi.engine.type=FLINK_SQL` launches Kyuubi 1.9.0's Flink SQL
Gateway-based engine in embedded local mode and executes Flink SQL (verified
with `SELECT 40+2 AS answer` -> `42`).

**Upstream limitation found:** Kyuubi 1.9.0's Flink engine rejects Flink
1.20.5 (`only Flink 1.16, 1.17, 1.18, 1.19 are supported now`), so the
experimental front uses a 1.19.2 distribution while the production kappa job
stays on the Flink 1.20.5 session cluster. The front is intentionally marked
experimental and is not the kappa data path; the protocol label is updated to
JDBC / Kyuubi Thrift (Flink SQL engine).

## 4. Semantic Spark Thrift alternative path

- `spark-sts` now runs Spark 4.1.4 with the Iceberg starter jars, the
  read-only `serving.token`, and a catalog-configured Thrift Server entrypoint
  (`iac/compute/spark/sts-entrypoint.sh`) against Unity Catalog's Iceberg REST surface
  (`spark.sql.defaultCatalog=unity`); clients open database `kappa` so the
  governed namespace resolves.
- `src/alembic_platform/semantics/api.py` supports `POST /metrics/{name}/query?engine=kyuubi`
  (default, primary) and `?engine=spark-thrift` (alternative). The Spark path
  opens a PyHive JDBC connection to `spark-sts:10000`, maps `platform.` to
  `unity.` and returns the engine name in the response. Unknown engines return
  `400`.

Live check: both engines execute `revenue` over `unity.kappa.trips`; the
verification asserts the Spark path returns a non-null result with
`"engine":"spark-thrift"`. The Thrift Server also passes the governed-table
count query alongside the original `40+2` beeline check.

## Verification results

| Check | Result |
| :--- | :--- |
| `tests/semantics/test_ontology_curation.py` | 4 passed |
| `compose/verify/compute/verify-workloads.sh` | **14 passed, 0 failed** (includes curated ontology merge) |
| `compose/verify/serving/verify-apps.sh` | **64 passed, 0 failed** |
| Grafana live | rule provisioned + firing; bridge POST logged; Kafka `alerts` contains probe |
| Kyuubi `FLINK_SQL` | `SELECT 40+2` returns 42 |
| Semantic Spark Thrift | `revenue` returns non-null rows with `engine=spark-thrift` |
| `compose/verify/docs/verify-docs.sh` | **12 passed, 0 failed** |

## Limits

- The Grafana probe is intentionally always firing to verify the real alert
  pipeline on a healthy laptop; reconnect it to a real SLO alert condition for
  a shared deployment.
- Ontology curation is Git-only (no write API): edits are reviewed and applied
  through rebuild.
- The experimental Kyuubi Flink engine uses Flink 1.19.2 locally while the
  kappa cluster is 1.20.5; upgrading Kyuubi to a version supporting Flink 1.20
  would unify the versions.
- The Spark Thrift Server is the single-tenant reference path using the
  read-only serving token; Kyuubi remains the primary multi-tenant gateway.
