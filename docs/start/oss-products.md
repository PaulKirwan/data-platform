# Open source products in the platform stack

Alembic is built from open-source projects and open
standards. This page is a human-readable inventory of the products in the
running reference stack, grouped in layers from **storage** at the bottom to
**presentation** at the top. Exact pinned versions and their constraints are in
[the version matrix](../reference/versions.md); the architecture model is in
[`system.arch.yaml`](../architecture/overview.md).

The platform also relies on open standards and protocols — S3 API, Iceberg
REST Catalog OpenAPI, Kafka wire protocol, JSON Schema, OIDC, OpenLineage,
OTLP, PostgreSQL wire protocol and Parquet — which are implemented by the
products below rather than being separate services.

!!! note "Products versus repository code"
    Names in `backticks` such as `serving` or `src/alembic_platform/serving/webapp` are small
    platform-specific services or libraries written in this repository. The
    third-party OSS projects that power them are listed alongside them.

## Layered stack at a glance

<figure class="stack-figure">
  <img class="stack-diagram" src="/start/assets/oss-products-stack.svg" alt="Layered stack diagram of Alembic: ten layers from storage and lakehouse table formats at the bottom, through databases, event streaming, ingestion, compute and SQL gateways, catalog and lineage, observability and operations, query and BI, and application backend APIs, to presentation and documentation at the top." width="1200" height="1482" loading="lazy">
  <figcaption>Layered view of the open-source stack from storage at the bottom to presentation at the top. Layer numbers match the sections below; solid chips are third-party OSS products or specs and dashed chips are repository services. The diagram is illustrative and highlights selected major products — see the tables below for the complete inventory, versions and duplicate-functionality notes.</figcaption>
</figure>

## 1. Storage and lakehouse table formats

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **pgsty/silo** (maintained MinIO fork) | `RELEASE.2026-10-26T00-00-00Z` | S3-compatible object store for the lakehouse. Holds Iceberg data and metadata files, Bronze/Silver/Gold tables, telemetry tables and external exports under `data/lakehouse/`. Replaced MinIO community images, which were withdrawn from public registries. |
| **Apache Iceberg** | `1.11.0` runtime clients | Open table format providing snapshots, schema evolution, manifest lists, snapshot expiry/compaction and time travel. Tables are governed through Unity Catalog's Iceberg REST endpoint; the bi-temporal serving view reads Iceberg snapshot history directly. |
| **Apache Parquet** | Standard file format | Columnar file format inside Iceberg data files and for external artefacts: downloaded TLC monthly parquet, staging files and the BI export `exports.trips_by_vendor`. |
| **PyIceberg** | `>=0.9,<0.11` (with `s3fs`) | Python Iceberg client used by serving, export publishing, Bronze replay, dead-letter quarantine and the Supabase catalog mirror for REST-catalog reads/writes and S3 access. |
| **PyArrow** | `>=17,<19` in the ingest image | Python columnar data/Parquet library used to read TLC files, normalise data and write Parquet/Arrow tables used by PyIceberg and exports. |

## 2. Databases and durable state

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **PostgreSQL** | `16.9` (four separate instances) | Relational metadata and application state, isolated per concern: `ucdb` is the Unity Catalog metastore; `registry-db` stores Apicurio schemas; `metabase-db` is Metabase's application database; `marquez-db` stores OpenLineage namespaces, jobs, datasets and runs. All use bind-mounted host directories. |
| **PostgreSQL 17 (`supabase/postgres`)** | `17.6.1.136` | Dedicated Supabase application database (`supabase-db`) with Supabase schemas and extensions (auth, storage, realtime, `_supabase`; bundled extensions include pgsodium, pg_net, pg_graphql, pg_cron, supautils, pgmq and orioledb). Also backs Supavisor pooling and the catalog-mirror table `public.platform_tables`. |
| **SQLite** | Bundled with Python; FTS5 enabled | Embedded file database: `data/ontology/ontology.db` for the ontology graph, Grafana state, Dagster runtime state, and the documentation MCP's searchable SQLite FTS5 index. |

## 3. Event streaming and schema contracts

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **Apache Kafka** | `3.9.0` (KRaft) | Event backbone with finite per-topic retention and bind-mounted logs. Topics include `trips.raw`, `trips.dlq`, `trips.processed`, `alerts`, `telemetry.live.*` and `telemetry.replay.*`; internal clients use `kafka:9092`, host tools use `127.0.0.1:9094`. |
| **Apicurio Registry** | `2.6.13.Final` (SQL storage) | Open-source schema registry storing the trip-event JSON Schema and enforcing a `BACKWARD` compatibility rule. The ingest producer and seed loader validate payloads against the registered schema and route invalid events to `trips.dlq`. |
| **JSON Schema** | Draft 2020-12; `jsonschema` Python validator | The trip-event contract format registered in Apicurio and checked into `src/alembic_platform/streaming/ingest/trip_event.schema.json`. |

## 4. Ingestion and event-driven applications

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **Python** | `3.12` app images; `3.11` for docs index/MCP build images | Implementation language for ingestion, Spark pipeline entrypoints, serving/semantic/ontology APIs, agents, portal, chaos API, webhook/event services and docs tooling. |
| **FastAPI + Uvicorn** | `fastapi>=0.115,<1`, `uvicorn>=0.30,<1` | ASGI framework/server for the platform's Python HTTP services: `ingest`, `serving`, `semantic`, `ontology`, `portal`, `chaos-api`, alert bridge and agent tool APIs. |
| **confluent-kafka** | `>=2.5,<3` (librdkafka client) | Python Kafka producer/consumer client used by the seed loader, DLQ consumer, event consumer/notification sink and monitoring agents. |
| **Dagster** | `1.13.33` (`dagster` + `dagster-webserver`) | Orchestrator and scheduler for export, reconciliation, maintenance, replay, telemetry rollups and ontology rebuild jobs; runs a webserver and daemon with SQLite state in `data/orch/` and launches jobs through Docker. |
| **`src/alembic_platform/streaming/ingest` / `src/alembic_platform/streaming/events` / `src/alembic_platform/observability/grafana/bridge.py`** | Repository Python services | Platform code built on the products above: pinned TLC download and normalisation, seed loading, DLQ quarantine consumer, processed-trip event consumer, alert notification sink and Grafana webhook-to-Kafka bridge. |

Other Python libraries in the shared application/ingest images:

| Library | Version / pin | Purpose |
| :--- | :--- | :--- |
| **PyHive + Apache Thrift / SASL** | `pyhive>=0.7,<0.8`, `thrift>=0.16,<0.23` | HiveServer2/Thrift clients used by the semantic API to execute metric SQL over Kyuubi and Spark Thrift Server, including SASL/PLAIN connections. |
| **pyspark-client** | `4.1.4` | Lightweight Spark Connect client used by agent tools and platform test code without shipping a full Spark distribution. |
| **jsonschema** | `>=4.21,<5` | JSON Schema validation for the trip-event contract in ingest and tests. |
| **requests + PyYAML** | `requests>=2.31,<3`, `pyyaml>=6.0.1,<7` | HTTP calls to Unity Catalog/Supabase/Ossie/API services and YAML loading for models, configs and the docs source catalog. |
| **s3fs** | Via `pyiceberg[s3fs,pyarrow]` | S3-compatible filesystem adapter used by PyIceberg/PyArrow and export/replay tools. |
| **Docker SDK for Python** | `docker>=7,<8` | Docker Engine API access in platform operations/telemetry and orchestration helpers. |

## 5. Compute, stream processing and SQL gateways

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **Apache Spark 4.1** | `4.1.4` (`apache/spark:4.1.4-python3`) | Primary compute runtime: batch Bronze/Silver/Gold jobs, Structured Streaming lambda/kappa/telemetry jobs, reconciliation, maintenance, exports and lineage probe. Speaks Iceberg REST and OpenLineage. |
| **Spark Connect** (Spark module) | Bundled in Spark `4.1.4` | Decoupled gRPC session server on `127.0.0.1:15002` for notebooks, agents and interactive SQL. |
| **Spark Thrift Server** (Spark module) | Bundled in Spark `4.1.4` | Catalog-configured JDBC/ODBC endpoint on `127.0.0.1:10000`, used as the single-tenant reference path and the alternative semantic metric engine (`engine=spark-thrift`). |
| **Apache Spark 3.5** | `3.5.10` (`apache/spark:3.5.10-python3` / `-java17`) | Second Spark generation kept for the Livy path and the Kyuubi shared engine pool, both using Iceberg `1.11` clients to reach the same governed catalog. |
| **Apache Livy** | `0.9.0-incubating` | REST API for submitting and monitoring Spark 3.5 batch jobs; pairs with the Spark 3.x generation. |
| **Apache Kyuubi** | `1.9.0` | Multi-tenant JDBC/ODBC and Thrift SQL gateway over pooled Spark 3.5 SQL engines, serving governed catalog tables and `exports.*`. Also fronts an experimental Flink SQL engine (`kyuubi.engine.type=FLINK_SQL`). |
| **Apache Flink** | `1.20.5` session cluster + `1.19.2` front distribution | Stateful stream-processing alternative used for the kappa comparison writing `kappa_flink.trips` with Kafka and Iceberg connectors. The `1.19.2` distribution is mounted only for Kyuubi 1.9's experimental Flink SQL engine, because Kyuubi 1.9 supports Flink 1.16–1.19 while the kappa cluster remains on `1.20.5`. |
| **`src/alembic_platform/compute/pipelines`** | Repository PySpark jobs | Pipeline code executed with the Spark runtimes: Bronze load, lambda speed, kappa stream, telemetry landing/rollups/replay, reconciliation, maintenance, Gold exports and lineage probe. |

## 6. Catalog, identity, governance and lineage

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **Unity Catalog OSS** | `0.7.0` (`unitycatalog/unitycatalog`) | Governed Iceberg REST Catalog, namespace/table lifecycle, credential vending, owner metadata and SQL privilege model. Backed by its PostgreSQL metastore and fronted by Dex OIDC token exchange; all Spark, PyIceberg, Trino, Flink, Kyuubi and agent clients resolve tables through it. |
| **Dex** | `2.46.1` (`dexidp/dex:v2.46.1-alpine`) | OIDC identity provider issuing client-credentials tokens for service identities (`svc-platform`, `svc-serving`, `svc-agents`), exchanged by Unity Catalog and validated by the Portal/chaos control plane. |
| **OpenLineage** | Spark integration `1.56.0` (`openlineage-spark_2.13-1.56.0.jar`) | Open lineage event standard and Spark listener emitting dataset/job/run events from Spark 4.1 workloads to Marquez over HTTP. |
| **Marquez** | `0.51.1` API + `0.51.1` Web (`marquezproject/*`), PostgreSQL store | Reference OpenLineage implementation: REST/GraphQL API for namespaces, jobs, datasets, runs and lineage graphs, plus the Marquez Web UI on `127.0.0.1:13003`; search is disabled in the reference deployment. |
| **`src/alembic_platform/semantics/ontology`** | Python + SQLite | Platform code harvesting Unity Catalog metadata, Ossie models and a Git-reviewed curation manifest into the agent-facing ontology graph. |

## 7. Observability and platform operations

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **OpenTelemetry Collector (Contrib)** | `0.120.0` (`otel/opentelemetry-collector-contrib`) | Receives OTLP logs/metrics/traces from instrumented services, applies redaction, buffers to disk and exports telemetry envelopes to Kafka. A Python `telemetry-agent` adds Docker logs, container gauges and probes for infrastructure containers. |
| **Prometheus** | `2.54.1` (`prom/prometheus`) | Time-series store scraping the serving API's `/metrics` every 10 s, backing the plugin-free Grafana metric dashboards and alerting. |
| **Grafana** | `11.3.0` (`grafana/grafana`) | Visualization and alerting surface with file-provisioned dashboards (core Prometheus datasource) and alerting that fires webhooks to the alert bridge and Kafka `alerts`. |
| **Docker Engine + Docker Compose** | Compose v2 stack (profiles: core, jobs, apps, compute, observability) | Container runtime, health checks, bind-mounted state and service lifecycle for the whole reference stack; used by Dagster, the chaos harness and the chaos API. |
| **`src/alembic_platform/operations/chaos`, `src/alembic_platform/serving/portal` control plane, `src/alembic_platform/observability/telemetry_agent.py`** | Repository Python services | Platform operations code: recovery drills and service actions (Dex/RBAC gated), landing page/config/control plane, and infrastructure telemetry collection. |

## 8. Query, semantic layers and BI

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **Trino** | `484` (`trinodb/trino`) | Single-node read-only distributed SQL query engine over the Unity Catalog Iceberg REST catalog with vended credentials and native S3 file system. Cube uses Trino as its direct lakehouse SQL path; loopback UI/API at `127.0.0.1:8085`. |
| **Apache Ossie** | `0.3.x` (incubating semantic spec) + `src/alembic_platform/semantics` | Open semantic interchange specification and platform implementation. YAML models define governed trip datasets, metrics, dimensions and contracts; the FastAPI semantic API serves definitions and executes metric SQL through Kyuubi or Spark Thrift Server. |
| **Cube Core** | `1.8.39` (`cubejs/cube:v1.8.39`) | BI semantic layer over Trino (`iceberg.lambda.trips`, `iceberg.exports.trips_by_vendor`). Exposes cubes over REST/GraphQL (`127.0.0.1:14000`) and a PostgreSQL-protocol SQL API (`127.0.0.1:15432`) used by Metabase. Runs in production mode with in-memory cache/queue (no Cube Store). |
| **Metabase** | `0.65.9.4` (`metabase/metabase`) | Business-intelligence application for dashboards and self-service questions, connected to Cube's SQL API as a PostgreSQL database and backed by its own PostgreSQL app DB. AI features can use the external Workbench Model Gateway. |
| **`src/alembic_platform/serving`** | Python + FastAPI + PyIceberg | Curated data API and bi-temporal query surface (`127.0.0.1:8002`) over governed tables; also exposes Prometheus metrics. |

## 9. Application backend (BaaS) and platform API services

The self-hosted **Supabase** stack is the application-facing backend. It is
composed of the following official open-source components, all running on the
Compose network and exposed through the Envoy gateway at
`http://127.0.0.1:54321`:

| Component | Version / pin | What it does |
| :--- | :--- | :--- |
| **Supabase self-hosted config** | official image set, vendored under `iac/serving/supabase/` | Wiring, database init scripts, Envoy routes, Edge Runtime and Supabase schemas that compose the BaaS stack. |
| **PostgreSQL 17 (`supabase/postgres`)** | `17.6.1.136` | Application database with Supabase roles/schemas/extensions; see [Databases](#2-databases-and-durable-state). |
| **PostgREST** | `14.18` (`postgrest/postgrest`) | Generates the REST API from the PostgreSQL `public` schema; serves `public.platform_tables` to anon/authenticated clients and accepts service-role writes from the catalog mirror. Routed at `/rest/v1`. |
| **GoTrue (Supabase Auth)** | `2.199.0` (`supabase/gotrue`) | Email signup, password grant, JWT issuance and session management for application end users; routed at `/auth/v1`. |
| **Storage API** | `1.98.7` (`supabase/storage-api`) | S3-like object storage API for application files, with a local file backend under `data/supabase/storage/`; routed at `/storage/v1`. |
| **imgproxy** | `4.0.25` (`ghcr.io/imgproxy/imgproxy`) | On-the-fly image resizing/format transformation used by Supabase Storage. |
| **Realtime** | `2.177.1` (`supabase/realtime`, Elixir) | Streams PostgreSQL changes to clients over websockets; routed at `/realtime/v1`. |
| **Edge Runtime** | `1.79.2` (`supabase/edge-runtime`, Deno) | Deno-based edge function runtime hosting the `hello` function; routed at `/functions/v1`. |
| **Supabase Studio** | `2026.11.30-sha-2135b29` (`supabase/studio`) | Web administration console for database tables, SQL, auth, storage and functions; served at gateway root with dashboard basic auth and directly at `127.0.0.1:13004`. |
| **postgres-meta** | `0.100.1` (`supabase/postgres-meta`) | PostgreSQL metadata/introspection API backing Studio; routed at `/pg`. |
| **Supavisor** | `2.10.2` (`supabase/supavisor`, Elixir) | PostgreSQL connection pooler exposing session (`54322`) and transaction (`54324`) endpoints with tenant `data-platform`. |
| **Envoy** | `1.39.6` (`envoyproxy/envoy`) | Supabase API gateway: routes REST/Auth/Storage/Realtime/Functions/Studio, enforces apikey checks and Studio basic auth, handles websockets and CORS for the BaaS routes. |

Platform API services built on FastAPI and the Python libraries above:

| Service | Built with | Purpose |
| :--- | :--- | :--- |
| `semantic-api` | Python, FastAPI, Ossie models, PyHive/JDBC | Serves metric/dimension definitions and executes metric SQL via Kyuubi (primary) or Spark Thrift Server (alternative). |
| `ontology-api` / builder | Python, FastAPI, SQLite | Rebuilds and serves ontology entities/relations and read-only curation manifest for agents. |
| `serving` | Python, FastAPI, PyIceberg | Curated data API, telemetry views, bi-temporal queries and Prometheus metrics. |
| `ingest` | Python, FastAPI, confluent-kafka, PyIceberg/PyArrow | TLC download, normalisation, batch/stream seed loading, schema validation and replay; DLQ consumer writes quarantine tables. |
| `agents` | Python, MCP SDK, HTTP/Kafka/Spark Connect clients | Read-only catalog/metrics/ontology/serving tools, rule-based monitoring, evaluation against telemetry and Model Gateway client. |
| `src/alembic_platform/serving/supabase/sync_catalog.py` | Python, Unity Catalog REST, PostgREST | Mirrors the Unity Catalog table inventory into `public.platform_tables` using the service-role key. |
| `portal` | Python, FastAPI, HTML/CSS/JS | Landing page, component gallery, read-only config registry and Dex/RBAC-gated control plane. |
| `chaos-api` / `alert-bridge` | Python, FastAPI, Docker Engine API / Kafka client | Recovery drills and service actions; Grafana alert webhook to Kafka `alerts`. |

## 10. Presentation, front ends and documentation

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **Platform Portal** | Repository Python + FastAPI + server-rendered HTML/CSS/JS | Landing page (`127.0.0.1:8005`) with system overview, component gallery tiles, configuration registry, UI navigation and the IdP-gated control plane. |
| **BaaS Web App** | Vanilla HTML/CSS/ES modules + `nginx:1.29.8-alpine` | User-facing single-page front end (`127.0.0.1:13005`) consuming Supabase Auth, PostgREST and Edge Functions; runtime config is injected from environment, no API keys baked into the image. |
| **JupyterLab** | `4.x` (`jupyterlab>=4.2,<5`) | Notebook workspace (`127.0.0.1:8888`) with PySpark `4.1.4`, pandas, PyArrow, matplotlib, grpcio/zstandard and Spark Connect for interactive analytics and curated example notebooks. |
| **Zensical** | `0.1.6` | Static documentation site generator that builds `docs/` (user guide, architecture pages, decisions, evidence) with content tabs for multi-format diagrams and strict link validation. |
| **nginx** | `1.29.8-alpine` | Static HTTP server for the documentation site (`127.0.0.1:8086`) and the BaaS web app (`127.0.0.1:13005`); read-only/loopback only. |
| **MCP Python SDK** | `2.3.0` with SQLite FTS5 | Documentation MCP server (`127.0.0.1:8087/mcp`) exposing searchable docs, architecture entities, decisions and connection recipes to agents over Streamable HTTP. |
| **D4 tooling** | `2.3.1` | Vendored diagram-driven documentation compiler, linter, policy/conformance/assurance tooling with scoped warning budgets, visual/print polish (strengthened external fill, cross-boundary width across adapters, optional classic theme), closed PlantUML outputs and SVG/PlantUML/Structurizr/Markdown generators. The sidecar `system.arch.yaml` is the architecture source of truth. |
| **draw.io desktop** | `32.8.0` | Build-time exporter that turns compiled `.drawio` views into the static SVGs shown in the authoritative default diagram tab; not a runtime service. |
| **PlantUML CLI** | `1.2024.8` (`plantuml/plantuml:1.2024.8`) | Build-time renderer that turns compiled `.puml` views into the SVGs shown in the PlantUML diagram tab; not a runtime service. |
| **Structurizr CLI** | `2026.09.19` (`structurizr/structurizr:2026.09.19`) | Build-time exporter that turns compiled `.dsl` workspaces into PlantUML and the SVGs shown in the Structurizr diagram tab plus notation key; not a runtime service. |
| **Node.js** | `22` (`node:22-slim`) | Verification-only runtime for the BaaS web app's shared ES-module smoke test. Cube Core and Marquez Web images also embed their own Node.js runtimes. |
| **`src/alembic_platform/docs` MCP / index builder** | Repository Python + SQLite FTS5 | Builds the read-only documentation index and serves it through the MCP server. |

### UI surfaces at a glance

| UI surface | Delivered by | Main audience / purpose |
| :--- | :--- | :--- |
| Platform Portal | FastAPI server-rendered portal | Everyone: navigation, config registry, component gallery, control plane |
| BaaS Web App | Static SPA on nginx | Application end users/demo: Supabase Auth, catalog mirror and Edge Function |
| Supabase Studio | Supabase Studio + postgres-meta | Developers/admins: inspect and manage Supabase database, auth, storage and functions |
| Grafana | Grafana | Operators: platform telemetry, Prometheus metrics and alerting |
| Metabase | Metabase | Business users: questions and dashboards over Cube semantic models |
| Marquez Web | Marquez Web | Engineers: OpenLineage jobs, datasets and lineage graphs |
| JupyterLab | JupyterLab | Analysts/engineers: notebooks through Spark Connect and platform APIs |
| Trino UI | Bundled with Trino | SQL users: read-only ad-hoc queries over the Iceberg catalog |

## 11. Delivery, Git and CI

| Product | Version / pin | What it does and where it is used |
| :--- | :--- | :--- |
| **Platform Deployment API** | `1.0.0` (`src/alembic_platform/deployment`) | Environment-aware plan/apply/rollback service (`127.0.0.1:8206`) hosting the shared planner/policy/adapters, scoped OIDC authorization, immutable versions, idempotency, plan-hash binding and provenance. See [Deployment API](../domains/delivery/deployment-api.md). |
| **Forgejo** | `12.0.0` (`codeberg.org/forgejo/forgejo`) | Loopback-only local Git forge (`forgejo.localhost:13030`, bound on `127.0.0.1:13030`, SSH `13031`) for the `gitci` testbed and external demo project repository. |
| **Woodpecker CI** | `v3.21.0` server + agent (`woodpeckerci/woodpecker-*`) | Loopback-only pipeline server/UI (`127.0.0.1:13032`) and Docker runner for the Git testbed. The runner is root-equivalent and local-only. |
| **Alembic Control Plane** | separate repository `data-platform-control-plane` (`v1.1.0`) | SVG/React governance UI, Git proposal client and UI-managed promotion service; API `127.0.0.1:8100`, UI `127.0.0.1:8101`. Published architecture under [Delivery → Control plane](../domains/delivery/control-plane/index.md). |
| **Deployment PostgreSQL / Forgejo DB** | PostgreSQL `16.9` | Durable state for deployment API/versions/audit (`data/deployment-db/`) and Forgejo/Woodpecker metadata (`data/forgejo-db/`). |

## Duplicate or overlapping functionality

Several areas have more than one product with overlapping capabilities. The
table records why both exist in the reference stack and the boundary between
them.

| Overlap | Products involved | Why both exist and how they are divided |
| :--- | :--- | :--- |
| **Object/blob storage** | pgsty/silo vs Supabase Storage API | Silo is the S3-compatible lakehouse data plane for Iceberg tables and analytics. Supabase Storage is an application-facing object API using a local file backend for app files (with imgproxy transforms). They are separate stores; Supabase can be configured for S3 backend later but the reference uses its own local storage. |
| **PostgreSQL instances** | PostgreSQL 16.9 (`ucdb`, `registry-db`, `metabase-db`, `marquez-db`) vs PostgreSQL 17 (`supabase-db`) | Each has a distinct owner, schema and lifecycle: UC catalog metadata, Apicurio schemas, Metabase app state, Marquez lineage and Supabase application/auth/storage state. They are separate instances rather than a shared cluster so an upgrade or failure in one product does not couple to another; Supabase uses the PostgreSQL 17 Supabase image with its extensions. |
| **Identity/token providers** | Dex OIDC vs Supabase GoTrue | Dex issues client-credentials OIDC tokens for service identities, Unity Catalog authorization and the Portal/chaos control plane. GoTrue authenticates application end users and issues Supabase JWTs for PostgREST/Storage/Realtime. Both issue JWTs, but they serve different principals and are not federated in this reference. |
| **Stream processing** | Apache Spark Structured Streaming vs Apache Flink | Spark is the primary engine for lambda speed, kappa and telemetry streams plus batch workloads. Flink is deliberately a second engine for the controlled kappa comparison (`kappa_flink`) and has an experimental Kyuubi Flink SQL front using a separate Flink 1.19.2 distribution. The three pipeline targets are reconciled by `src/alembic_platform/compute/pipelines/reconcile.py`; the comparison is the point, not accidental duplication. |
| **Spark execution and access paths** | Apache Livy vs Spark Connect vs Spark Thrift Server vs Apache Kyuubi | All reach Spark SQL/workloads, but for different clients: Livy submits REST batch jobs to Spark 3.5; Spark Connect is gRPC interactive sessions on Spark 4.1; Spark Thrift Server is single-tenant JDBC on Spark 4.1; Kyuubi is multi-tenant JDBC/ODBC over pooled Spark 3.5 engines. They also span the two Spark generations (4.1 catalog-configured paths vs the 3.5 Livy/Kyuubi path), so they are not interchangeable. |
| **SQL endpoints and PostgreSQL wire protocol** | Kyuubi `:10009`, Spark Thrift `:10000`, Trino `:8085`, Cube SQL API `:15432`, Supabase Supavisor `:54322`/`:54324`, Unity Catalog PostgreSQL `:5432` | Multiple SQL surfaces speak similar protocols but expose different engines and slices: Trino is read-only Iceberg SQL for BI/Cube; Kyuubi/Spark Thrift are Spark SQL gateways; Cube SQL is a semantic-layer API over PostgreSQL wire; Supavisor pools the Supabase app database; the UC PostgreSQL port is metadata only. PostgreSQL-protocol listeners are not interchangeable and have different auth/read-only rules. |
| **Semantic layers** | Apache Ossie vs Cube Core | Ossie is the governed semantic specification and API for metrics, dimensions and contracts used by the platform and agents. Cube Core is the BI-serving semantic model over Trino, with its own cubes and SQL API for Metabase. Overlapping measures (trip counts, revenue, average distance) are manually mirrored and reviewed together; neither is generated from the other, so they can drift until a shared authoring source is added. |
| **HTTP APIs and gateways** | FastAPI services vs PostgREST vs Supabase Edge Runtime vs Envoy vs nginx | FastAPI powers the platform's hand-written APIs; PostgREST auto-generates a REST API over the Supabase `public` schema; Edge Runtime hosts Deno functions such as `hello`; Envoy only routes/authorizes the Supabase BaaS routes; nginx only serves static docs/webapp files. They all listen on HTTP but have different ownership, auth and data domains. |
| **Dashboards and user interfaces** | Platform Portal vs BaaS Web App vs Supabase Studio vs Metabase vs Grafana vs Marquez Web vs JupyterLab vs Trino UI | The Portal is navigation/config/control; the BaaS Web App is an end-user application over Supabase APIs; Studio is Supabase administration; Grafana is operational telemetry/alerting; Metabase is business BI over Cube; Marquez Web is dataset/job lineage; JupyterLab is notebook authoring; Trino UI is ad-hoc SQL. Several are visualization surfaces, but they serve different audiences and do not share a query model. |
| **Observability vs lineage** | OpenTelemetry Collector + Prometheus + Grafana vs OpenLineage + Marquez | OTel/Prometheus cover runtime logs, metrics, traces, probes and alerting; OpenLineage/Marquez cover Spark job/dataset lineage. Both are metadata about the platform, but one is operational telemetry and the other is data provenance; neither replaces the other. |
| **Orchestration vs control triggers** | Dagster vs Platform Portal control plane vs `chaos-api` vs Docker Compose | Dagster owns schedules and job runs; Docker Compose owns process lifecycle and health checks; the Portal control plane and `chaos-api` only trigger allow-listed Dagster jobs or recovery/service actions with Dex/RBAC checks. There is no second job scheduler or second compose orchestrator. |
| **Iceberg and Kafka clients across engines** | Spark 4.1/3.5 + PyIceberg + Trino + Flink Iceberg connectors; Kafka clients in Spark, Flink and Python | Every engine ships its own Iceberg/Kafka client implementation. They converge on the same Unity Catalog REST catalog, Iceberg version `1.11.0` clients and Kafka topics, but client versions and streaming semantics differ by engine; this is why the platform pins versions and verifies each access path separately. |

### Not active or retired paths

- **DuckDB / HTTPFS** is not a platform service; Cube's earlier local
  Parquet/DuckDB path was retired in favour of Trino, and the Cube Hive/SparkSQL
  driver is not used because it was incompatible with Kyuubi. DBCode may use its
  own local DuckDB-backed Parquet viewer for downloaded files.
- **Grafana Infinity plugin** is not used by the provisioned dashboards; they
  use the core Prometheus datasource backed by the Metrics Store.
- **Supabase optional proxy configs** (Kong/Caddy/nginx examples vendored from
  the upstream self-hosted Docker tree) are not active in this platform;
  Envoy is the running gateway.
- **Unity Catalog authorization** is active; anonymous catalog access is
  rejected. The older token-less mode is not used.
