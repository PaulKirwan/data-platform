# Version Matrix — Alembic

Pinned versions for the reference implementation. **Status: pending the
pre-build integration spike (DEC-DP-013)** — treat every row as provisional
until the spike has run. The spike verified a UC + PostgreSQL + Silo (MinIO
fork, DEC-DP-016) + Spark round-trip with vended credentials.

| Component | Provisional version | Notes / constraints |
| :--- | :--- | :--- |
| D4 tooling | **2.14.0** (includes v2.13.0, v2.12.0, v2.11.0 and earlier) | Layered Draw.io layout, named views, theme, governed-intent artifacts (`d4.contracts.yaml`, `*.ewp.yaml`, `*.evidence.yaml`), diff, validators, annotation-aware scan, assurance report, exceptions, agent execution governance, runtime snapshots, drift detection and portfolio; v2.0 adds risk-based `d4.policy.yaml`, `d4 conformance` and policy-annotated portfolio; v2.1–v2.11 add the default visual style, actor glyphs, scoped warning budgets, tabbed formats, reader/anatomy theme tokens and the page template; v2.12 adds monochrome-safe candidate tints, `layout.auto_node_height`/`max_node_height` and `display_width: 688`; v2.13 adds the shared label-wrap estimator, width diagnostics, `display_width >= 1`, reader hint fixes and IaC `@arch-rel` scanning; v2.14 makes width estimates monospace- and node-padding-aware for anatomy labels; sidecar schema remains `1.0` |
| Apache Iceberg | **1.11.0** for all UC REST clients (`iceberg-spark-runtime-3.5_2.12` and `4.1_2.13` both exist) / 1.7.1 only where unverified (Livy path until retest) | the earlier "3.5 cannot refresh vended credentials" limitation was the 1.7.1 client, not Spark 3.5 — see DEC-DP-019 amendment |
| Apache Ossie | 0.3.x (incubating spec) | semantic model spec; converter versions tracked with the spec |
| Cube Core | **1.8.39** (`cubejs/cube:v1.8.39`) | BI semantic layer; connects to Trino with the official Trino driver (DEC-DP-025) |
| Trino | **484** (`trinodb/trino:484`) | Single-node coordinator + Iceberg REST connector; Unity Catalog vended credentials, read-only, loopback-only |
| Metabase | **0.65.9.4** | BI application; connects to Cube's Postgres-protocol SQL API; dedicated PostgreSQL app DB |
| Workbench Model Gateway | `local-ai-tools` (external) | OpenAI-compatible LLM seam for agents and Metabase AI; started with `compose/init/agents/start-llm-gateway.sh` |
| Apache Kafka | 3.9.x (KRaft) | finite per-topic retention; log dirs on bind mounts |
| Apicurio Registry | **2.6.13.Final** (`apicurio/apicurio-registry-sql:2.6.13.Final`) | Apache-2.0 schema registry (chosen over Confluent SR for licensing); trip-event JSON Schema with BACKWARD compatibility, PostgreSQL storage |
| Forgejo | **12.0.0** (`codeberg.org/forgejo/forgejo:12.0.0`) | Local Project Git Forge (`CNT-SOURCECONTROL`) in the dedicated loopback-only `gitci` compose profile; PostgreSQL-backed durable state; project repositories live here (never in core repos); OAuth2 app for Woodpecker. |
| Woodpecker CI | **3.21.0** (`woodpeckerci/woodpecker-server:v3.21.0`, `woodpeckerci/woodpecker-agent:v3.21.0`) | Local project pipeline server + containerized Docker agent in the loopback-only `gitci` profile; agent mounts the Docker socket (root-equivalent, never exposed beyond laptop); pipelines call the Platform Deployment API CLI using scoped `woodpecker-demo` credentials. |
| Platform Deployment API | **1.0.0** (`src/alembic_platform/deployment`, `data-platform/deployment-api:latest`) | FastAPI + PostgreSQL shared deployment engine (planner/policy/adapters); `develop`/`uat`/`production` environment routing, scoped OIDC authorization, immutable versions, idempotent plan/apply/rollback with plan-hash binding and provenance. |
| Dex | **2.46.1** (`dexidp/dex:v2.46.1-alpine`) | OIDC provider; client-credentials service tokens exchanged for UC tokens; UC authorization enabled |
| OpenBao | **2.7.4** (`openbao/openbao:2.7.4`) | Provider-neutral keyvault backend behind the `CNT-KEYVAULT` broker API/sidecar (DEC-DP-030); KV v2 adapter, internal-only network, no direct client access; local reference uses dev mode, production hardening (raft/auto-unseal/AppRole/TLS) tracked |
| Apache Spark | **4.1.4** (Connect, Thrift Server / REST catalog path) + **3.5.10** (Livy path) | dual-generation per DEC-DP-017; UC connector is 4.x-only; Spark 4.1 Thrift Server is catalog-configured and backs semantic `engine=spark-thrift` |
| Apache Livy | 0.9.0 (`apache-livy-0.9.0-incubating_2.11-bin`, Apache archive) | pairs with Spark 3.x; jobs target the 3.5 runtime (DEC-DP-017); binary is source-of-truth from archive.apache.org |
| Unity Catalog OSS | 0.7.0 (image `unitycatalog/unitycatalog:latest`, digest `sha256:cdacdc5e…`, built 2026-10-13) | **spike stage 1 PASSED** (docs/evidence/dec-dp-013-stage1.md): PostgreSQL metastore round-trip verified. Postgres driver must be added to the classpath (mounted); delta staging routes 404 in this build — managed-table/vending flow goes through the real Spark client in stage 2; unitycatalog#844 risk still open |
| PostgreSQL | 16.9 | UC catalog metastore; data on bind mount |
| MinIO | replaced by **`pgsty/silo:RELEASE.2026-10-26T00-00-00Z`** (pinned) | MinIO community images were removed from Docker Hub (Sept 2026) and quay.io refuses anonymous pulls; the community edition is source-only/archived. Silo is a maintained MinIO fork: same S3 API, `MINIO_*` env contract, `mc` client, `/minio/health/live` and on-disk format. This is the spike-verified pin. |
| Dagster | **1.13.33** (`dagster` + `dagster-webserver`) | orchestrator for batch, rollups, maintenance, replay and reconciliation; SQLite state in `data/orch/` |
| OpenTelemetry Collector | pin: exact version recorded at the spike (0.1xx line) | redaction processor + persistent file buffer |
| Grafana | 11.3.0 | core Prometheus datasource (plugin-free dashboards); file-provisioned alert contact point/policy/probe rule; webhook-to-Kafka alert bridge |
| Prometheus | 2.54.1 | scrapes the serving API /metrics (10s); backs the Grafana datasource |
| Portainer CE | **2.45.6** (`portainer/portainer-ce:2.45.6`) | loopback-only container management UI (`CNT-PORTAINER`); mounts the Docker socket, state on `data/portainer/`; local reference admin credential uses a 12-character password that must be changed outside the laptop |
| Apache Kyuubi | **1.9.0** (`apache-kyuubi-1.9.0-bin.tgz`, Apache archive) | Spark 3.5 engine pool with iceberg **1.11** clients: serves governed catalog-managed tables with vended credentials and external exports; single-instance reference, ZooKeeper HA is the production topology (DEC-DP-019 amendments) |
| OpenLineage / Marquez | OpenLineage Spark integration **1.56.0** (`openlineage-spark_2.13-1.56.0.jar`); Marquez **0.51.1** API and web; PostgreSQL 16.9 | Spark 4.1 listener emits RunEvents over HTTP to Marquez (`CNT-LINEAGE`); search disabled in the reference store; lineage probe verified end to end (DEC-DP-026) |
| Supabase self-hosted | Postgres **17.6.1.136** (`supabase/postgres`), PostgREST **14.18**, GoTrue **2.199.0**, Storage API **1.98.7**, imgproxy **4.0.25**, Realtime **2.177.1**, Edge Runtime **1.79.2**, Studio **2026.11.30-sha-2135b29**, postgres-meta **0.100.1**, Supavisor **2.10.2**, Envoy **1.39.6** | `CNT-SUPABASE` in the `apps` profile; loopback gateway `127.0.0.1:54321`; configs vendored under `iac/serving/supabase/`; state bind-mounted under `data/supabase/` (DEC-DP-027) |
| Apache Flink | **1.20.5** (`flink:1.20.5-scala_2.12-java17`) + **1.19.2** distribution for the experimental Kyuubi `FLINK_SQL` front | session cluster; `iceberg-flink-runtime` **1.11.0** + `flink-sql-connector-kafka` **3.4.0-1.20**; runtime marks Hadoop provided, so shade `hadoop-client-api`/`hadoop-client-runtime` **3.3.6** into `/opt/flink/lib`; AWS SDK from `iceberg-aws-bundle` **1.11.0**. Reference job runs bounded batch for deterministic reconciliation (DEC-DP-019). Kyuubi 1.9's Flink engine supports Flink 1.16–1.19, hence the shared 1.19.2 front volume. |
| JupyterLab | 4.x | with Spark Connect client |
| Zensical | **0.1.6** | static documentation site (CNT-DOCS, DEC-DP-022); pinned in the image build stage, nginx serves the output; content tabs render all diagram formats per architecture page |
| draw.io desktop | **32.8.0** | build-time SVG export of the D4 `.drawio` views (`scripts/d4/export-architecture-svg.sh`); authoritative default diagram tab; not a runtime dependency |
| PlantUML CLI | **1.2024.8** (`plantuml/plantuml:1.2024.8`) | build-time SVG render of the D4 `.puml` views for the diagram tabs (`scripts/d4/render-puml-svgs.sh`); not a runtime dependency |
| Structurizr CLI | **2026.09.19** (`structurizr/structurizr:2026.09.19`) | build-time export of D4 `.dsl` workspaces to PlantUML, then SVG and notation key for the diagram tabs (`scripts/d4/render-structurizr-svgs.sh`); not a runtime dependency |
| MCP Python SDK | **2.3.0** | documentation MCP server (`CNT-DOCS.CMP-MCP`, DEC-DP-024); Streamable HTTP, protocol 2026-07-28 |
| nginx | **1.29.8-alpine** | static docs runtime (CNT-DOCS.CMP-WEB) and BaaS web app (CNT-WEBAPP) |
| Node.js | **22** (`node:22-slim`) | verification-only smoke runtime for the BaaS web app client (`src/alembic_platform/serving/webapp/smoke.mjs`); the app itself is dependency-free static HTML/CSS/ES modules |
| Python | 3.11.x | apps, pipelines tooling, ontology, agents |

## Known integration risks (spike checklist)

- Stage 1 **PASS** — `docs/evidence/dec-dp-013-stage1.md` (metastore persistence, REST, S3).
- Stage 2 **PASS** — `docs/evidence/dec-dp-013-stage2.md` (managed Iceberg tables, credential vending on Spark 4.1/iceberg 1.11).
- Stage 3 **PASS** — `docs/evidence/dec-dp-013-stage3.md` (Livy 0.9/Spark 3.5 batch round-trip, Thrift JDBC).
- **DEC-DP-013 pre-build gate: satisfied.**

1. ~~UC ↔ PostgreSQL metastore round-trip~~ — **verified** (persists across restarts).
2. ~~UC credential vending against MinIO-class stores~~ — **verified** via the Iceberg REST surface on Spark 4.1 **and** Spark 3.5 with iceberg 1.11 (JDBC via Kyuubi over managed tables). The earlier 1.7.1-client limitation is historical; DEC-DP-019 amendment.
3. ~~Livy 0.9.0 ↔ Spark 3.5.x job submission~~ — **verified** (batch round-trip; local-path whitelist and volume-writability notes in stage 3).
4. ~~Spark Thrift Server serving JDBC with the UC catalog configured~~ — **verified** 2026-12-18: Spark 4.1 Thrift Server serves `unity.kappa.trips` over JDBC with the read-only serving token and backs semantic `engine=spark-thrift`.
5. Structured Streaming checkpoint recovery from bind-mounted dirs after a container crash (chaos drill dependency).

| Alembic Control Plane | **1.2.9** (`../data-platform-control-plane`, separate repository) | Governance, Git proposal client and UI-managed promotion API/UI; API `127.0.0.1:8100`, UI `127.0.0.1:8101`; deployment execution is delegated to the platform Deployment API. |
