# D4 Work Breakdown

## [SYS-DATA-PLATFORM.CNT-AGENTS] Implement Agent Runtime
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-AGENTS`
**Description:** Agentic layer that interrogates the platform's data and acts as a prototype monitoring system, under the guardrails of DEC-DP-012 (read-only principal, query limits, tool allow-list, action audit). LLM access goes through the local-ai-tools Workbench Model Gateway abstraction; egress policy keeps sensitive prompts on local models.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-CHAOS] Implement Chaos Harness
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-CHAOS`
**Description:** Reliability drill tooling: crashes and restarts platform components and runs disk-loss/backup-restore drills on every durable store (Kafka logs, MinIO data, UC metastore, Grafana state, checkpoints), recording recovery evidence. Recovery claims per component are in DEC-DP-009.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-CHAOS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-CHAOS` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-EVENTAPPS] Implement Event-Driven Applications
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-EVENTAPPS`
**Description:** Traditional microservices triggered by messages on the event bus, publishing their own processed events, and routing platform alerts to notification sinks.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-GRAFANA] Implement Grafana Dashboards
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-GRAFANA`
**Description:** Visualization and alerting surface for live system interaction and replayed telemetry views, fed by the platform's own query serving app via the Infinity datasource plugin. Also hosts a lambda-vs-kappa comparison dashboard fed by the reconciliation metrics, and a disk-capacity alert.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-GRAFANA`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-GRAFANA` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-IDP] Implement Identity Provider
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-IDP`
**Description:** Dex OIDC provider issuing identities for services; persons reach governed data through front-door service identities in phase 1, with per-person end-user context propagation as the upgrade path (DEC-DP-014). The prerequisite for Unity Catalog authorization: UC users authenticate with the IdP and exchange tokens at /auth/tokens. Tokens and client secrets live in git-ignored env files; TLS is the upgrade path.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-IDP`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-IDP` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-INGEST] Implement Ingestion Gateway
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-INGEST`
**Description:** Seeds and feeds the platform from the TLC public data domain and publishes to Kafka. Delivery semantics: at-least-once with idempotent consumers keyed on a deterministic composite trip key (see DEC-DP-008).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-KAFKA] Implement Event Streaming
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KAFKA`
**Description:** Apache Kafka event bus carrying raw and processed domain events plus the platform's own telemetry. Partition log dirs are bind-mounted (data/kafka/) for durable streaming across restarts. Every topic has an explicit retention policy (finite, per-topic; see DEC-DP-010): the durable replay log for the domain is the Bronze Iceberg tables, not Kafka.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-LAKEHOUSE] Implement Iceberg Lakehouse
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-LAKEHOUSE`
**Description:** S3-compatible object store holding Apache Iceberg table data and metadata files. Data lives on a bind-mounted host directory tree (data/lakehouse/) so all durable state is plain laptop files. Run with health checks; the chaos harness drills recovery including disk-loss and restore drills.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-LAKEHOUSE`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-LAKEHOUSE` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-NOTEBOOKS] Implement Notebook Analytics
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-NOTEBOOKS`
**Description:** Interactive analytics workspace driving Spark through Spark Connect.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-NOTEBOOKS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-NOTEBOOKS` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-ONTOLOGY] Implement Semantic Ontology Layer
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-ONTOLOGY`
**Description:** Machine-readable platform ontology connecting agents to the platform: entities and relations for tables, pipelines, jobs, ownership and dependency, harvested from the Unity Catalog metadata, the Ossie models and this architecture sidecar itself. Lineage is out of scope for v1 (UC OSS does not emit Spark lineage; OpenLineage is the upgrade path).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-ONTOLOGY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-ONTOLOGY` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-ORCH] Implement Orchestration
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-ORCH`
**Description:** Scheduler and dependency manager for all batch and maintenance workloads: lambda batch layer, telemetry rollups, reconciliation, Iceberg maintenance, replay windows and ontology rebuilds. Owns schedules, retries and SLAs (see DEC-DP-010). Dagster metadata (DAGSTER_HOME SQLite) is a bind-mounted durable store (data/orch/) in the DEC-DP-009 inventory.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-ORCH`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-ORCH` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES] Implement Data Pipelines
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES`
**Description:** Spark workloads implementing the architectural patterns under study: lambda (batch + speed) and kappa, plus the platform's own telemetry, rollup, reconciliation and maintenance jobs. All jobs execute on the Spark runtime; per-table consistency contracts are defined in DEC-DP-008.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SEMANTIC] Implement Semantic Layer
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SEMANTIC`
**Description:** Apache Ossie semantic layer: declarative YAML models (datasets, metrics, dimensions) as the governed definition of business meaning, served over an API for BI tools and AI agents. Boundary with the ontology layer: Ossie owns metrics/dimensions/joins; the ontology layer owns platform metadata (tables, pipelines, ownership, dependency).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SERVING] Implement Query Serving App
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SERVING`
**Description:** Traditional application exposing curated data products and observability queries over REST to end users and Grafana.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SERVING`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SERVING` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SPARK] Implement Spark Compute
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SPARK`
**Description:** Apache Spark standalone cluster (master and worker containers are the deployable units) exposing every open access path: cluster runtime, Livy REST job server, Spark Connect server, and a Thrift Server for JDBC clients.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-TELEMETRY] Implement Telemetry Collection
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-TELEMETRY`
**Description:** OpenTelemetry collection tier: every instrumented container exports OTLP logs, metrics and traces here, and the collector forwards them onto the platform's own event streaming so observability data flows through the same pipes as business data. Includes a redaction processor (credentials and secrets scrubbed before landing) and an egress policy per DEC-DP-012.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-TELEMETRY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-TELEMETRY` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-UC] Implement Unity Catalog
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-UC`
**Description:** OSS Unity Catalog providing governance, ACLs, and the Iceberg REST Catalog API over the lakehouse. Catalog metadata persists in PostgreSQL (see CNT-UC.CMP-DB) whose data directory is bind-mounted (data/ucdb/); the chaos harness backs up and restores it.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-UC`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-UC` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS] Implement Data Interrogation Tools
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS`
**Description:** Agent tool surface: run Spark SQL over governed tables with a read-only principal and per-query row/time/cost limits, resolve entities and ownership through the ontology, fetch metric definitions from the semantic API. Tool invocations are allow-listed and audited onto the telemetry stream.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-AGENTS.CMP-EVAL] Implement Agent Evaluation Harness
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-AGENTS.CMP-EVAL`
**Description:** Scores monitoring-agent findings against recorded incidents and telemetry to measure false positives/negatives, making the prototype monitoring system verifiable.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS.CMP-EVAL`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS.CMP-EVAL` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-AGENTS.CMP-LLMCLIENT] Implement Model Gateway Client
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-AGENTS.CMP-LLMCLIENT`
**Description:** Implements the Workbench Model Gateway contract (packages/contracts): OpenAI-compatible chat and tools, model metadata, contract-version check, lease-aware busy handling. Provider choice (local vs remote) is gateway routing, invisible here; the egress policy in DEC-DP-012 restricts what may reach remote providers.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS.CMP-LLMCLIENT`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS.CMP-LLMCLIENT` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-AGENTS.CMP-MONITOR] Implement Monitoring Agents
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-AGENTS.CMP-MONITOR`
**Description:** Prototype monitoring agents watching telemetry streams, correlating anomalies across traces and logs, and publishing findings and alerts to the alert topics.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS.CMP-MONITOR`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-AGENTS.CMP-MONITOR` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-CHAOS.CMP-ROLLER] Implement Component Roller
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-CHAOS.CMP-ROLLER`
**Description:** Kills and restarts containers, simulates disk loss on bind mounts, restores from the latest backups (data/backups/, written by the backup jobs with an explicit retention policy), and records recovery evidence through the platform's own telemetry.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-CHAOS.CMP-ROLLER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-CHAOS.CMP-ROLLER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER] Implement Event Consumer Services
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER`
**Description:** Message-triggered microservices reacting to trip events and processed results; also consume the alert topics and hand notifications to the sink.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-NOTIFY] Implement Notification Sink
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-NOTIFY`
**Description:** Routes platform alerts and agent findings to the notification sink: a bind-mounted file (data/alerts/) in the reference phase; webhook channels are the upgrade path.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-NOTIFY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-NOTIFY` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-ALERTBRIDGE] Implement Alert Webhook Bridge
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-ALERTBRIDGE`
**Description:** Receives Grafana alert webhooks and publishes them onto the Kafka alert topics.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-ALERTBRIDGE`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-ALERTBRIDGE` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DASHBOARDS] Implement Grafana Server
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DASHBOARDS`
**Description:** Dashboards over the Curated Data API (Infinity/JSON API plugin) for realtime interaction views and reconciliation metrics; alerting fires webhooks at the alert bridge. State (dashboards, users, alert state) is a bind-mounted SQLite store included in backup drills.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DASHBOARDS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DASHBOARDS` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-IDP.CMP-OIDC] Implement OIDC Provider
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-IDP.CMP-OIDC`
**Description:** Issues and verifies OIDC identity tokens. In phase 1 every service holds a distinct identity so UC grants are per service user; persons act through front-door service identities until end-user context propagation lands.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-IDP.CMP-OIDC`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-IDP.CMP-OIDC` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-INGEST.CMP-DLQ] Implement Dead-letter Consumer
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-INGEST.CMP-DLQ`
**Description:** Consumes the dead-letter topic, records failure reasons, and writes malformed events to quarantine tables with DQ rule metadata for triage.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST.CMP-DLQ`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST.CMP-DLQ` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-INGEST.CMP-PRODUCER] Implement Event Producer
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-INGEST.CMP-PRODUCER`
**Description:** Produces raw trip events to Kafka after validating payloads against Apicurio-registered schemas.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST.CMP-PRODUCER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST.CMP-PRODUCER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER] Implement TLC Public Data Loader
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER`
**Description:** Downloads NYC TLC trip datasets, batch-loads Bronze Iceberg tables via PyIceberg, and streams replayed historical trips as a simulated live feed: event timestamps are preserved as event time, a simulated ingest clock drives processing time, and the replay rate is configurable. Resolves trip schemas against Apicurio before publishing, and can rebuild any event window from Bronze back onto Kafka (the hybrid replay path, DEC-DP-010).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER] Implement Kafka Brokers
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER`
**Description:** Broker cluster storing and serving event streams, including dead-letter, alert and replay topics.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY] Implement Apicurio Registry
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY`
**Description:** Schema registry (Apicurio, Apache-2.0) enforcing trip-event schema compatibility for producers. Consumer-side enforcement and registration of the JSON telemetry envelope are the upgrade path (the telemetry envelope is JSON per docs/telemetry-schema.md).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER] Implement Jupyter Workspace
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER`
**Description:** JupyterLab server with Spark Connect sessions and Iceberg catalogs mounted; notebooks persist on a bind-mounted host directory (data/notebooks/).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER] Implement Ontology Builder
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER`
**Description:** Harvests catalog metadata and Ossie semantic models, seeds domain relations from the D4 sidecar, and publishes the ontology graph on a schedule owned by the orchestrator.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH] Implement Ontology Graph Store
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH`
**Description:** SQLite-backed store serving ontology entities and relations for agent resolution queries.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER] Implement Job Scheduler
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`
**Description:** Defines schedules, dependencies, retries and SLAs for every Spark job; triggers Livy submissions and rebuilds.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH] Implement Lambda Batch Layer
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH`
**Description:** Scheduled Spark batch jobs (Dagster-managed) reading Bronze tables and building the authoritative Silver/Gold views under the lambda schema; the lambda architecture authoritative view.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA] Implement Kappa Pipeline
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA`
**Description:** Streaming-only pipeline serving all views from the event log under a separate kappa schema, for the controlled comparison defined in DEC-DP-010 (identical semantics, separate target tables, reconciled outputs).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-MAINT] Implement Iceberg Maintenance
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-MAINT`
**Description:** Scheduled compaction, snapshot expiry, orphan-file cleanup and manifest rewrite to keep tables healthy on a laptop disk; owned by the orchestrator with per-table retention policies.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-MAINT`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-MAINT` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-RECONCILE] Implement Reconciliation Job
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-RECONCILE`
**Description:** Compares lambda and kappa outputs table by table (row counts, checksums, freshness, latency) and writes the comparison metrics to a reconciliation table that the Grafana comparison dashboard reads (success criteria in DEC-DP-010).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-RECONCILE`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-RECONCILE` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-REPLAY] Implement Telemetry Replay Engine
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-REPLAY`
**Description:** Reads observability tables for a chosen time window and re-emits telemetry to isolated replay topics, stamping every record with replay_id/is_replay so downstream consumers can exclude or attribute replays deterministically.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-REPLAY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-REPLAY` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-ROLLUP] Implement Telemetry Rollups
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-ROLLUP`
**Description:** Scheduled pre-aggregation of telemetry into rollup tables so Grafana dashboards read small aggregates instead of scanning raw Iceberg at refresh cadence.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-ROLLUP`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-ROLLUP` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM] Implement Lambda Speed Layer
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM`
**Description:** Spark Structured Streaming jobs consuming Kafka with event-time watermarks and late-data handling, continuously merging into Iceberg tables under the lambda schema (speed view).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-TELEMETRY] Implement Telemetry Pipeline
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-TELEMETRY`
**Description:** Structured Streaming job consuming the live telemetry topic family (telemetry.live.*) defined in docs/telemetry-schema.md and committing logs, metrics, traces and audit envelopes into Iceberg observability tables. Consumes only telemetry.live.*; replay topics are name-isolated and every replayed record carries a replay_id marker.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-TELEMETRY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-TELEMETRY` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS] Implement Ossie Semantic Models
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS`
**Description:** Declarative Ossie YAML datasets, metrics, dimensions and relationships bound to governed tables; validated in CI.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE] Implement Semantic API
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE`
**Description:** Reads the Ossie models, resolves bound tables through the catalog, serves semantic definitions over HTTPS/JSON, and executes metric expressions by submitting the Ossie SQL to the Spark Thrift Server.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR] Implement Ossie Spec Validator
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR`
**Description:** CI job validating Ossie YAML against the Ossie spec, checking bound tables exist in the catalog, and validating per-table data-product contracts (DEC-DP-015).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI] Implement Curated Data API
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI`
**Description:** Resolves governed tables through the catalog and serves both curated data products and observability queries (live and replayed telemetry, including rollups) over REST for apps and Grafana's Infinity datasource.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SPARK.CMP-CONNECT] Implement Spark Connect Server
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SPARK.CMP-CONNECT`
**Description:** Spark Connect gRPC endpoint for decoupled interactive sessions from notebooks, APIs and IDEs.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-CONNECT`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-CONNECT` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SPARK.CMP-LIVY] Implement Livy Server
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SPARK.CMP-LIVY`
**Description:** Livy REST server for submitting and monitoring Spark jobs over HTTPS. Version pinned per docs/versions.md (Livy 0.9.0 line pairs with Spark 3.x).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-LIVY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-LIVY` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME] Implement Spark Runtime
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME`
**Description:** Spark standalone master and workers executing all submitted workloads. Structured Streaming checkpoints live on bind-mounted host directories (data/checkpoints/).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SPARK.CMP-STH] Implement Spark Thrift Server
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SPARK.CMP-STH`
**Description:** JDBC/ODBC endpoint over Spark SQL so external BI tools can query governed tables through the catalog.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-STH`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-STH` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-TELEMETRY.CMP-COLLECTOR] Implement OpenTelemetry Collector
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-TELEMETRY.CMP-COLLECTOR`
**Description:** Receives OTLP telemetry from all instrumented containers, applies the redaction processor, buffers to a persistent file-backed queue (no data loss by design), and exports envelopes to Kafka. Telemetry schema is defined before build per DEC-DP-003/012.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-TELEMETRY.CMP-COLLECTOR`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-TELEMETRY.CMP-COLLECTOR` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ] Implement Governance and ACLs
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ`
**Description:** UC privilege model enforced on every catalog request (server.authorization=enable). Identities come from Dex OIDC (CNT-IDP), exchanged at /auth/tokens; every service runs as its own UC user with credentials from git-ignored env files (DEC-DP-014). UC OSS provides no audit-log facility; access auditing is limited to captured server logs, with a full audit facility as the upgrade path.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-UC.CMP-DB] Implement Catalog Metastore
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-UC.CMP-DB`
**Description:** PostgreSQL database holding catalog metadata (databases, tables, credentials bindings, grants). Data directory bind-mounted; backup/restore drilled by the chaos harness.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-DB`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-DB` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI] Implement Iceberg REST Catalog API
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI`
**Description:** Serves the Iceberg REST Catalog spec: namespace/table lifecycle, loads, commits, credential vending. All table access is authorized here.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI` to the implementation.
- [ ] Add a test referencing the ID.

## [REL-AGENT-SEMANTIC-01] Implement Fetch AI-ready semantic context
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENT-SEMANTIC-01`
**Description:** Fetch AI-ready semantic context from EXT-AGENT to SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE; via HTTPS / JSON; synchronous; classification: public: semantic definitions; resilience: Retry with exponential backoff; cached model fallback
**Required annotation:** `@arch-rel: REL-AGENT-SEMANTIC-01`
**Required test name:** `Test_REL_AGENT_SEMANTIC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENT-SEMANTIC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENT_SEMANTIC_01_Behaviour`.

## [REL-AGENTS-IDP-01] Implement Obtain read-only service identity
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENTS-IDP-01`
**Description:** Agents authenticate as a distinct read-only UC user via OIDC (DEC-DP-014).
**Required annotation:** `@arch-rel: REL-AGENTS-IDP-01`
**Required test name:** `Test_REL_AGENTS_IDP_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENTS-IDP-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENTS_IDP_01_Behaviour`.

## [REL-AGENTS-KAFKA-01] Implement Watch telemetry, publish findings and alerts
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENTS-KAFKA-01`
**Description:** Watch telemetry, publish findings and alerts from SYS-DATA-PLATFORM.CNT-AGENTS.CMP-MONITOR to SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER; via Kafka wire protocol; asynchronous; classification: internal: alerts
**Required annotation:** `@arch-rel: REL-AGENTS-KAFKA-01`
**Required test name:** `Test_REL_AGENTS_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENTS-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENTS_KAFKA_01_Behaviour`.

## [REL-AGENTS-KAFKA-02] Implement Consume findings stream
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENTS-KAFKA-02`
**Description:** The harness evaluates the findings the monitor actually publishes.
**Required annotation:** `@arch-rel: REL-AGENTS-KAFKA-02`
**Required test name:** `Test_REL_AGENTS_KAFKA_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENTS-KAFKA-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENTS_KAFKA_02_Behaviour`.

## [REL-AGENTS-MODELGW-01] Implement Generate completions via OpenAI-compatible gateway
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENTS-MODELGW-01`
**Description:** Generate completions via OpenAI-compatible gateway from SYS-DATA-PLATFORM.CNT-AGENTS.CMP-LLMCLIENT to EXT-MODELGW; via HTTPS / OpenAI-compatible JSON; synchronous; classification: internal: prompts and telemetry; resilience: Lease-aware busy handling and per-model fallback; contract-version check at startup
**Required annotation:** `@arch-rel: REL-AGENTS-MODELGW-01`
**Required test name:** `Test_REL_AGENTS_MODELGW_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENTS-MODELGW-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENTS_MODELGW_01_Behaviour`.

## [REL-AGENTS-ONTOLOGY-01] Implement Resolve entities and ownership
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENTS-ONTOLOGY-01`
**Description:** Resolve entities and ownership from SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS to SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH; via HTTPS / JSON; synchronous; classification: internal: ontology metadata
**Required annotation:** `@arch-rel: REL-AGENTS-ONTOLOGY-01`
**Required test name:** `Test_REL_AGENTS_ONTOLOGY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENTS-ONTOLOGY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENTS_ONTOLOGY_01_Behaviour`.

## [REL-AGENTS-SEMANTIC-01] Implement Fetch metric definitions
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENTS-SEMANTIC-01`
**Description:** Fetch metric definitions from SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS to SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE; via HTTPS / JSON; synchronous; classification: public: semantic definitions
**Required annotation:** `@arch-rel: REL-AGENTS-SEMANTIC-01`
**Required test name:** `Test_REL_AGENTS_SEMANTIC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENTS-SEMANTIC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENTS_SEMANTIC_01_Behaviour`.

## [REL-AGENTS-SPARK-01] Implement Interrogate tables via Spark SQL
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENTS-SPARK-01`
**Description:** Read-only principal, per-query row/time/cost limits, allow-listed tools, audited actions (DEC-DP-012).
**Required annotation:** `@arch-rel: REL-AGENTS-SPARK-01`
**Required test name:** `Test_REL_AGENTS_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENTS-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENTS_SPARK_01_Behaviour`.

## [REL-AGENTS-TELEMETRY-01] Implement Export OTLP logs, metrics, traces and agent action audit
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENTS-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces and agent action audit from SYS-DATA-PLATFORM.CNT-AGENTS to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-AGENTS-TELEMETRY-01`
**Required test name:** `Test_REL_AGENTS_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENTS-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENTS_TELEMETRY_01_Behaviour`.

## [REL-AGENTS-UC-01] Implement Read findings and telemetry for evaluation
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENTS-UC-01`
**Description:** Scores agent findings against recorded incidents; the prototype monitoring system is verifiable.
**Required annotation:** `@arch-rel: REL-AGENTS-UC-01`
**Required test name:** `Test_REL_AGENTS_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENTS-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENTS_UC_01_Behaviour`.

## [REL-ANALYST-GRAFANA-01] Implement Monitor dashboards
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ANALYST-GRAFANA-01`
**Description:** Monitor dashboards from PER-ANALYST to SYS-DATA-PLATFORM.CNT-GRAFANA; via HTTPS; synchronous
**Required annotation:** `@arch-rel: REL-ANALYST-GRAFANA-01`
**Required test name:** `Test_REL_ANALYST_GRAFANA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ANALYST-GRAFANA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ANALYST_GRAFANA_01_Behaviour`.

## [REL-ANALYST-SERVING-01] Implement Consume curated data products
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ANALYST-SERVING-01`
**Description:** Consume curated data products from PER-ANALYST to SYS-DATA-PLATFORM.CNT-SERVING; via HTTPS / JSON; synchronous
**Required annotation:** `@arch-rel: REL-ANALYST-SERVING-01`
**Required test name:** `Test_REL_ANALYST_SERVING_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ANALYST-SERVING-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ANALYST_SERVING_01_Behaviour`.

## [REL-ANALYST-SPARK-01] Implement Run ad-hoc SQL and analysis
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ANALYST-SPARK-01`
**Description:** Run ad-hoc SQL and analysis from PER-ANALYST to SYS-DATA-PLATFORM.CNT-SPARK.CMP-CONNECT; via Spark Connect / gRPC; synchronous
**Required annotation:** `@arch-rel: REL-ANALYST-SPARK-01`
**Required test name:** `Test_REL_ANALYST_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ANALYST-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ANALYST_SPARK_01_Behaviour`.

## [REL-BI-SEMANTIC-01] Implement Fetch Ossie semantic models
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-BI-SEMANTIC-01`
**Description:** Fetch Ossie semantic models from EXT-BI to SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE; via HTTPS / JSON; synchronous; classification: public: semantic definitions; resilience: Retry with exponential backoff; cached model fallback
**Required annotation:** `@arch-rel: REL-BI-SEMANTIC-01`
**Required test name:** `Test_REL_BI_SEMANTIC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-BI-SEMANTIC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_BI_SEMANTIC_01_Behaviour`.

## [REL-BI-SPARK-01] Implement Query governed tables over JDBC
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-BI-SPARK-01`
**Description:** BI tools speak SQL; the Iceberg REST catalog API is table lifecycle, not a query API.
**Required annotation:** `@arch-rel: REL-BI-SPARK-01`
**Required test name:** `Test_REL_BI_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-BI-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_BI_SPARK_01_Behaviour`.

## [REL-CHAOS-KAFKA-01] Implement Crash, lose disks and restore for recovery drills
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-CHAOS-KAFKA-01`
**Description:** Crash, lose disks and restore for recovery drills from SYS-DATA-PLATFORM.CNT-CHAOS.CMP-ROLLER to SYS-DATA-PLATFORM.CNT-KAFKA; via Docker Compose API; synchronous
**Required annotation:** `@arch-rel: REL-CHAOS-KAFKA-01`
**Required test name:** `Test_REL_CHAOS_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-CHAOS-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_CHAOS_KAFKA_01_Behaviour`.

## [REL-CHAOS-LAKEHOUSE-01] Implement Crash, lose disks and restore for recovery drills
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-CHAOS-LAKEHOUSE-01`
**Description:** Crash, lose disks and restore for recovery drills from SYS-DATA-PLATFORM.CNT-CHAOS.CMP-ROLLER to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via Docker Compose API; synchronous
**Required annotation:** `@arch-rel: REL-CHAOS-LAKEHOUSE-01`
**Required test name:** `Test_REL_CHAOS_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-CHAOS-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_CHAOS_LAKEHOUSE_01_Behaviour`.

## [REL-CHAOS-ORCH-01] Implement Crash and restart for recovery drills
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-CHAOS-ORCH-01`
**Description:** Verifies the scheduler recovers and resumes its SLAs.
**Required annotation:** `@arch-rel: REL-CHAOS-ORCH-01`
**Required test name:** `Test_REL_CHAOS_ORCH_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-CHAOS-ORCH-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_CHAOS_ORCH_01_Behaviour`.

## [REL-CHAOS-SPARK-01] Implement Crash and restart for recovery drills
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-CHAOS-SPARK-01`
**Description:** Also verifies checkpoint recovery of streaming jobs.
**Required annotation:** `@arch-rel: REL-CHAOS-SPARK-01`
**Required test name:** `Test_REL_CHAOS_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-CHAOS-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_CHAOS_SPARK_01_Behaviour`.

## [REL-CHAOS-TELEMETRY-01] Implement Export OTLP drill evidence
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-CHAOS-TELEMETRY-01`
**Description:** Export OTLP drill evidence from SYS-DATA-PLATFORM.CNT-CHAOS to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-CHAOS-TELEMETRY-01`
**Required test name:** `Test_REL_CHAOS_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-CHAOS-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_CHAOS_TELEMETRY_01_Behaviour`.

## [REL-CHAOS-UC-01] Implement Crash, back up and restore catalog state
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-CHAOS-UC-01`
**Description:** Includes the PostgreSQL metastore backup/restore drill.
**Required annotation:** `@arch-rel: REL-CHAOS-UC-01`
**Required test name:** `Test_REL_CHAOS_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-CHAOS-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_CHAOS_UC_01_Behaviour`.

## [REL-DEV-EVENTAPPS-01] Implement Build and deploy event-driven services
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-DEV-EVENTAPPS-01`
**Description:** Build and deploy event-driven services from PER-DEV to SYS-DATA-PLATFORM.CNT-EVENTAPPS; via CI/CD; synchronous
**Required annotation:** `@arch-rel: REL-DEV-EVENTAPPS-01`
**Required test name:** `Test_REL_DEV_EVENTAPPS_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-DEV-EVENTAPPS-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_DEV_EVENTAPPS_01_Behaviour`.

## [REL-DEV-SEMANTIC-01] Implement Author Ossie semantic models
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-DEV-SEMANTIC-01`
**Description:** Author Ossie semantic models from PER-DEV to SYS-DATA-PLATFORM.CNT-SEMANTIC; via Git; synchronous
**Required annotation:** `@arch-rel: REL-DEV-SEMANTIC-01`
**Required test name:** `Test_REL_DEV_SEMANTIC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-DEV-SEMANTIC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_DEV_SEMANTIC_01_Behaviour`.

## [REL-ENG-CHAOS-01] Implement Trigger recovery drills
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ENG-CHAOS-01`
**Description:** Trigger recovery drills from PER-ENG to SYS-DATA-PLATFORM.CNT-CHAOS; via HTTPS; synchronous
**Required annotation:** `@arch-rel: REL-ENG-CHAOS-01`
**Required test name:** `Test_REL_ENG_CHAOS_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ENG-CHAOS-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ENG_CHAOS_01_Behaviour`.

## [REL-ENG-NOTEBOOKS-01] Implement Author and run notebooks
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ENG-NOTEBOOKS-01`
**Description:** Author and run notebooks from PER-ENG to SYS-DATA-PLATFORM.CNT-NOTEBOOKS; via HTTPS; synchronous
**Required annotation:** `@arch-rel: REL-ENG-NOTEBOOKS-01`
**Required test name:** `Test_REL_ENG_NOTEBOOKS_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ENG-NOTEBOOKS-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ENG_NOTEBOOKS_01_Behaviour`.

## [REL-ENG-ONTOLOGY-01] Implement Curate ontology relations
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ENG-ONTOLOGY-01`
**Description:** Curate ontology relations from PER-ENG to SYS-DATA-PLATFORM.CNT-ONTOLOGY; via Git; synchronous
**Required annotation:** `@arch-rel: REL-ENG-ONTOLOGY-01`
**Required test name:** `Test_REL_ENG_ONTOLOGY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ENG-ONTOLOGY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ENG_ONTOLOGY_01_Behaviour`.

## [REL-ENG-SPARK-01] Implement Submit batch Spark jobs
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ENG-SPARK-01`
**Description:** Submit batch Spark jobs from PER-ENG to SYS-DATA-PLATFORM.CNT-SPARK.CMP-LIVY; via Livy REST / HTTPS; synchronous
**Required annotation:** `@arch-rel: REL-ENG-SPARK-01`
**Required test name:** `Test_REL_ENG_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ENG-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ENG_SPARK_01_Behaviour`.

## [REL-ENG-SPARK-02] Implement Develop pipelines interactively
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ENG-SPARK-02`
**Description:** Develop pipelines interactively from PER-ENG to SYS-DATA-PLATFORM.CNT-SPARK.CMP-CONNECT; via Spark Connect / gRPC; synchronous
**Required annotation:** `@arch-rel: REL-ENG-SPARK-02`
**Required test name:** `Test_REL_ENG_SPARK_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ENG-SPARK-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ENG_SPARK_02_Behaviour`.

## [REL-EVENTAPPS-EVENTAPPS-01] Implement Route alerts to notification sink
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-EVENTAPPS-EVENTAPPS-01`
**Description:** Route alerts to notification sink from SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER to SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-NOTIFY; via In-process / webhook; synchronous; classification: internal: alerts
**Required annotation:** `@arch-rel: REL-EVENTAPPS-EVENTAPPS-01`
**Required test name:** `Test_REL_EVENTAPPS_EVENTAPPS_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-EVENTAPPS-EVENTAPPS-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_EVENTAPPS_EVENTAPPS_01_Behaviour`.

## [REL-EVENTAPPS-KAFKA-01] Implement Consume trip events and publish processed results
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-EVENTAPPS-KAFKA-01`
**Description:** Consume trip events and publish processed results from SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER to SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER; via Kafka wire protocol; asynchronous; classification: public: open data replayed
**Required annotation:** `@arch-rel: REL-EVENTAPPS-KAFKA-01`
**Required test name:** `Test_REL_EVENTAPPS_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-EVENTAPPS-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_EVENTAPPS_KAFKA_01_Behaviour`.

## [REL-EVENTAPPS-KAFKA-02] Implement Consume alert topics and route notifications
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-EVENTAPPS-KAFKA-02`
**Description:** Closes the monitoring feedback loop: alerts and agent findings reach a sink.
**Required annotation:** `@arch-rel: REL-EVENTAPPS-KAFKA-02`
**Required test name:** `Test_REL_EVENTAPPS_KAFKA_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-EVENTAPPS-KAFKA-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_EVENTAPPS_KAFKA_02_Behaviour`.

## [REL-EVENTAPPS-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-EVENTAPPS-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-EVENTAPPS to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-EVENTAPPS-TELEMETRY-01`
**Required test name:** `Test_REL_EVENTAPPS_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-EVENTAPPS-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_EVENTAPPS_TELEMETRY_01_Behaviour`.

## [REL-GRAFANA-GRAFANA-01] Implement Fire alert webhooks at the bridge
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-GRAFANA-GRAFANA-01`
**Description:** Fire alert webhooks at the bridge from SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DASHBOARDS to SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-ALERTBRIDGE; via HTTPS / webhook; synchronous; classification: internal: alerts
**Required annotation:** `@arch-rel: REL-GRAFANA-GRAFANA-01`
**Required test name:** `Test_REL_GRAFANA_GRAFANA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-GRAFANA-GRAFANA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_GRAFANA_GRAFANA_01_Behaviour`.

## [REL-GRAFANA-KAFKA-01] Implement Publish alert events
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-GRAFANA-KAFKA-01`
**Description:** Grafana alerting fires webhooks; the bridge publishes them onto the alert topics.
**Required annotation:** `@arch-rel: REL-GRAFANA-KAFKA-01`
**Required test name:** `Test_REL_GRAFANA_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-GRAFANA-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_GRAFANA_KAFKA_01_Behaviour`.

## [REL-GRAFANA-SERVING-01] Implement Query live and replayed telemetry
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-GRAFANA-SERVING-01`
**Description:** Via the Infinity/JSON API datasource plugin; reads rollup tables for refresh-cadence queries.
**Required annotation:** `@arch-rel: REL-GRAFANA-SERVING-01`
**Required test name:** `Test_REL_GRAFANA_SERVING_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-GRAFANA-SERVING-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_GRAFANA_SERVING_01_Behaviour`.

## [REL-GRAFANA-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-GRAFANA-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-GRAFANA to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-GRAFANA-TELEMETRY-01`
**Required test name:** `Test_REL_GRAFANA_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-GRAFANA-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_GRAFANA_TELEMETRY_01_Behaviour`.

## [REL-IDP-TELEMETRY-01] Implement Export OTLP logs and metrics
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-IDP-TELEMETRY-01`
**Description:** Export OTLP logs and metrics from SYS-DATA-PLATFORM.CNT-IDP to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-IDP-TELEMETRY-01`
**Required test name:** `Test_REL_IDP_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-IDP-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_IDP_TELEMETRY_01_Behaviour`.

## [REL-INGEST-KAFKA-01] Implement Publish raw trip events
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-KAFKA-01`
**Description:** At-least-once produce; delivery semantics per DEC-DP-008.
**Required annotation:** `@arch-rel: REL-INGEST-KAFKA-01`
**Required test name:** `Test_REL_INGEST_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_KAFKA_01_Behaviour`.

## [REL-INGEST-KAFKA-02] Implement Feed replayed trips to the producer
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-KAFKA-02`
**Description:** The producer is the single publication path into Kafka; the seed loader is its input.
**Required annotation:** `@arch-rel: REL-INGEST-KAFKA-02`
**Required test name:** `Test_REL_INGEST_KAFKA_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-KAFKA-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_KAFKA_02_Behaviour`.

## [REL-INGEST-KAFKA-03] Implement Consume dead-letter topic
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-KAFKA-03`
**Description:** Closes the dead-letter loop promised in the ingest resilience policy.
**Required annotation:** `@arch-rel: REL-INGEST-KAFKA-03`
**Required test name:** `Test_REL_INGEST_KAFKA_03_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-KAFKA-03` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_KAFKA_03_Behaviour`.

## [REL-INGEST-LAKEHOUSE-01] Implement Write Bronze trip files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-LAKEHOUSE-01`
**Description:** Write Bronze trip files from SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: public: open data
**Required annotation:** `@arch-rel: REL-INGEST-LAKEHOUSE-01`
**Required test name:** `Test_REL_INGEST_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_LAKEHOUSE_01_Behaviour`.

## [REL-INGEST-LAKEHOUSE-02] Implement Write quarantine tables
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-LAKEHOUSE-02`
**Description:** Malformed events with DQ rule metadata for triage and reprocessing.
**Required annotation:** `@arch-rel: REL-INGEST-LAKEHOUSE-02`
**Required test name:** `Test_REL_INGEST_LAKEHOUSE_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-LAKEHOUSE-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_LAKEHOUSE_02_Behaviour`.

## [REL-INGEST-LAKEHOUSE-03] Implement Read Bronze to rebuild event windows
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-LAKEHOUSE-03`
**Description:** The hybrid replay path (DEC-DP-010): Bronze is the durable log; the loader re-streams any window onto Kafka.
**Required annotation:** `@arch-rel: REL-INGEST-LAKEHOUSE-03`
**Required test name:** `Test_REL_INGEST_LAKEHOUSE_03_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-LAKEHOUSE-03` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_LAKEHOUSE_03_Behaviour`.

## [REL-INGEST-REGISTRY-01] Implement Validate against registered schemas
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-REGISTRY-01`
**Description:** Trip event schemas are the domain contract; incompatible payloads go to the dead-letter topic.
**Required annotation:** `@arch-rel: REL-INGEST-REGISTRY-01`
**Required test name:** `Test_REL_INGEST_REGISTRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-REGISTRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_REGISTRY_01_Behaviour`.

## [REL-INGEST-REGISTRY-02] Implement Resolve trip schemas
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-REGISTRY-02`
**Description:** The seed loader validates replayed trips against the same registry before feeding the producer.
**Required annotation:** `@arch-rel: REL-INGEST-REGISTRY-02`
**Required test name:** `Test_REL_INGEST_REGISTRY_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-REGISTRY-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_REGISTRY_02_Behaviour`.

## [REL-INGEST-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-INGEST to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-INGEST-TELEMETRY-01`
**Required test name:** `Test_REL_INGEST_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_TELEMETRY_01_Behaviour`.

## [REL-INGEST-UC-01] Implement Commit Bronze batch loads
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-UC-01`
**Description:** Commit Bronze batch loads from SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / HTTPS; synchronous; classification: public: open data
**Required annotation:** `@arch-rel: REL-INGEST-UC-01`
**Required test name:** `Test_REL_INGEST_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_UC_01_Behaviour`.

## [REL-INGEST-UC-02] Implement Commit quarantine tables
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-UC-02`
**Description:** Commit quarantine tables from SYS-DATA-PLATFORM.CNT-INGEST.CMP-DLQ to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / HTTPS; synchronous; classification: internal: quarantine
**Required annotation:** `@arch-rel: REL-INGEST-UC-02`
**Required test name:** `Test_REL_INGEST_UC_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-UC-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_UC_02_Behaviour`.

## [REL-KAFKA-TELEMETRY-01] Implement Export broker logs and metrics
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-KAFKA-TELEMETRY-01`
**Description:** Export broker logs and metrics from SYS-DATA-PLATFORM.CNT-KAFKA to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-KAFKA-TELEMETRY-01`
**Required test name:** `Test_REL_KAFKA_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-KAFKA-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_KAFKA_TELEMETRY_01_Behaviour`.

## [REL-LAKEHOUSE-TELEMETRY-01] Implement Export object-store logs and metrics
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-LAKEHOUSE-TELEMETRY-01`
**Description:** Export object-store logs and metrics from SYS-DATA-PLATFORM.CNT-LAKEHOUSE to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-LAKEHOUSE-TELEMETRY-01`
**Required test name:** `Test_REL_LAKEHOUSE_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-LAKEHOUSE-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_LAKEHOUSE_TELEMETRY_01_Behaviour`.

## [REL-NOTEBOOKS-SPARK-01] Implement Execute Spark sessions from notebooks
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-NOTEBOOKS-SPARK-01`
**Description:** Execute Spark sessions from notebooks from SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER to SYS-DATA-PLATFORM.CNT-SPARK.CMP-CONNECT; via Spark Connect / gRPC; synchronous
**Required annotation:** `@arch-rel: REL-NOTEBOOKS-SPARK-01`
**Required test name:** `Test_REL_NOTEBOOKS_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-NOTEBOOKS-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_NOTEBOOKS_SPARK_01_Behaviour`.

## [REL-NOTEBOOKS-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-NOTEBOOKS-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-NOTEBOOKS to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-NOTEBOOKS-TELEMETRY-01`
**Required test name:** `Test_REL_NOTEBOOKS_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-NOTEBOOKS-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_NOTEBOOKS_TELEMETRY_01_Behaviour`.

## [REL-ONTOLOGY-GRAPH-01] Implement Publish ontology graph
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ONTOLOGY-GRAPH-01`
**Description:** Publish ontology graph from SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER to SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH; via SQLite; synchronous; classification: internal: ontology metadata
**Required annotation:** `@arch-rel: REL-ONTOLOGY-GRAPH-01`
**Required test name:** `Test_REL_ONTOLOGY_GRAPH_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ONTOLOGY-GRAPH-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ONTOLOGY_GRAPH_01_Behaviour`.

## [REL-ONTOLOGY-SEMANTIC-01] Implement Ingest Ossie semantic models
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ONTOLOGY-SEMANTIC-01`
**Description:** Ingest Ossie semantic models from SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER to SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS; via File / HTTPS; synchronous; classification: public: semantic definitions
**Required annotation:** `@arch-rel: REL-ONTOLOGY-SEMANTIC-01`
**Required test name:** `Test_REL_ONTOLOGY_SEMANTIC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ONTOLOGY-SEMANTIC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ONTOLOGY_SEMANTIC_01_Behaviour`.

## [REL-ONTOLOGY-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ONTOLOGY-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-ONTOLOGY to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-ONTOLOGY-TELEMETRY-01`
**Required test name:** `Test_REL_ONTOLOGY_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ONTOLOGY-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ONTOLOGY_TELEMETRY_01_Behaviour`.

## [REL-ONTOLOGY-UC-01] Implement Harvest catalog metadata
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ONTOLOGY-UC-01`
**Description:** Harvest catalog metadata from SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / UC APIs; synchronous; classification: internal: ontology metadata
**Required annotation:** `@arch-rel: REL-ONTOLOGY-UC-01`
**Required test name:** `Test_REL_ONTOLOGY_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ONTOLOGY-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ONTOLOGY_UC_01_Behaviour`.

## [REL-ORCH-ONTOLOGY-01] Implement Trigger ontology rebuilds
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ORCH-ONTOLOGY-01`
**Description:** Trigger ontology rebuilds from SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER to SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER; via HTTPS / JSON; synchronous
**Required annotation:** `@arch-rel: REL-ORCH-ONTOLOGY-01`
**Required test name:** `Test_REL_ORCH_ONTOLOGY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ORCH-ONTOLOGY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ORCH_ONTOLOGY_01_Behaviour`.

## [REL-ORCH-SPARK-01] Implement Submit scheduled jobs
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ORCH-SPARK-01`
**Description:** Batch layer, rollups, reconciliation, maintenance and replay windows with retries and SLAs.
**Required annotation:** `@arch-rel: REL-ORCH-SPARK-01`
**Required test name:** `Test_REL_ORCH_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ORCH-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ORCH_SPARK_01_Behaviour`.

## [REL-ORCH-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ORCH-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-ORCH to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-ORCH-TELEMETRY-01`
**Required test name:** `Test_REL_ORCH_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ORCH-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ORCH_TELEMETRY_01_Behaviour`.

## [REL-PIPELINES-KAFKA-01] Implement Consume event streams
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-KAFKA-01`
**Description:** Consume event streams from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM to SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER; via Kafka wire protocol; asynchronous; classification: public: open data replayed
**Required annotation:** `@arch-rel: REL-PIPELINES-KAFKA-01`
**Required test name:** `Test_REL_PIPELINES_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_KAFKA_01_Behaviour`.

## [REL-PIPELINES-KAFKA-02] Implement Consume event streams (Kappa)
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-KAFKA-02`
**Description:** Consume event streams (Kappa) from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA to SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER; via Kafka wire protocol; asynchronous; classification: public: open data replayed
**Required annotation:** `@arch-rel: REL-PIPELINES-KAFKA-02`
**Required test name:** `Test_REL_PIPELINES_KAFKA_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-KAFKA-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_KAFKA_02_Behaviour`.

## [REL-PIPELINES-KAFKA-03] Implement Consume telemetry streams
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-KAFKA-03`
**Description:** Live topics only (telemetry.live.*); replay topics are isolated and marked.
**Required annotation:** `@arch-rel: REL-PIPELINES-KAFKA-03`
**Required test name:** `Test_REL_PIPELINES_KAFKA_03_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-KAFKA-03` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_KAFKA_03_Behaviour`.

## [REL-PIPELINES-KAFKA-04] Implement Re-emit telemetry to isolated replay topics
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-KAFKA-04`
**Description:** Every replayed record carries replay_id/is_replay; consumers attribute or exclude replays.
**Required annotation:** `@arch-rel: REL-PIPELINES-KAFKA-04`
**Required test name:** `Test_REL_PIPELINES_KAFKA_04_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-KAFKA-04` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_KAFKA_04_Behaviour`.

## [REL-PIPELINES-LAKEHOUSE-01] Implement Write Silver speed-view files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-LAKEHOUSE-01`
**Description:** Write Silver speed-view files from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-PIPELINES-LAKEHOUSE-01`
**Required test name:** `Test_REL_PIPELINES_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_LAKEHOUSE_01_Behaviour`.

## [REL-PIPELINES-LAKEHOUSE-02] Implement Read Bronze, write Silver and Gold files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-LAKEHOUSE-02`
**Description:** Read Bronze, write Silver and Gold files from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-PIPELINES-LAKEHOUSE-02`
**Required test name:** `Test_REL_PIPELINES_LAKEHOUSE_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-LAKEHOUSE-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_LAKEHOUSE_02_Behaviour`.

## [REL-PIPELINES-LAKEHOUSE-03] Implement Write streaming-served table files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-LAKEHOUSE-03`
**Description:** Write streaming-served table files from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-PIPELINES-LAKEHOUSE-03`
**Required test name:** `Test_REL_PIPELINES_LAKEHOUSE_03_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-LAKEHOUSE-03` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_LAKEHOUSE_03_Behaviour`.

## [REL-PIPELINES-LAKEHOUSE-04] Implement Write logs, metrics and traces files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-LAKEHOUSE-04`
**Description:** Write logs, metrics and traces files from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-TELEMETRY to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-PIPELINES-LAKEHOUSE-04`
**Required test name:** `Test_REL_PIPELINES_LAKEHOUSE_04_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-LAKEHOUSE-04` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_LAKEHOUSE_04_Behaviour`.

## [REL-PIPELINES-LAKEHOUSE-05] Implement Read observability tables for replay windows
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-LAKEHOUSE-05`
**Description:** Read observability tables for replay windows from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-REPLAY to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-PIPELINES-LAKEHOUSE-05`
**Required test name:** `Test_REL_PIPELINES_LAKEHOUSE_05_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-LAKEHOUSE-05` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_LAKEHOUSE_05_Behaviour`.

## [REL-PIPELINES-LAKEHOUSE-06] Implement Compact, expire and clean up table files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-LAKEHOUSE-06`
**Description:** Scheduled Iceberg maintenance keeping the laptop disk healthy.
**Required annotation:** `@arch-rel: REL-PIPELINES-LAKEHOUSE-06`
**Required test name:** `Test_REL_PIPELINES_LAKEHOUSE_06_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-LAKEHOUSE-06` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_LAKEHOUSE_06_Behaviour`.

## [REL-PIPELINES-LAKEHOUSE-07] Implement Write rollup table files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-LAKEHOUSE-07`
**Description:** Write rollup table files from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-ROLLUP to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-PIPELINES-LAKEHOUSE-07`
**Required test name:** `Test_REL_PIPELINES_LAKEHOUSE_07_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-LAKEHOUSE-07` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_LAKEHOUSE_07_Behaviour`.

## [REL-PIPELINES-SPARK-01] Implement Execute batch, streaming and maintenance jobs
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-SPARK-01`
**Description:** Every pipeline workload (lambda, kappa, telemetry, rollups, reconciliation, maintenance) runs on the Spark runtime.
**Required annotation:** `@arch-rel: REL-PIPELINES-SPARK-01`
**Required test name:** `Test_REL_PIPELINES_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_SPARK_01_Behaviour`.

## [REL-PIPELINES-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-PIPELINES to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-PIPELINES-TELEMETRY-01`
**Required test name:** `Test_REL_PIPELINES_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_TELEMETRY_01_Behaviour`.

## [REL-PIPELINES-UC-01] Implement Commit streaming micro-batches
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-01`
**Description:** Commit streaming micro-batches from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / HTTPS; synchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-01`
**Required test name:** `Test_REL_PIPELINES_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_01_Behaviour`.

## [REL-PIPELINES-UC-02] Implement Commit batch table updates
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-02`
**Description:** Commit batch table updates from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / HTTPS; synchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-02`
**Required test name:** `Test_REL_PIPELINES_UC_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_02_Behaviour`.

## [REL-PIPELINES-UC-03] Implement Commit streaming-only table updates
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-03`
**Description:** Commits to the separate kappa schema per DEC-DP-010.
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-03`
**Required test name:** `Test_REL_PIPELINES_UC_03_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-03` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_03_Behaviour`.

## [REL-PIPELINES-UC-04] Implement Commit observability tables
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-04`
**Description:** Commit observability tables from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-TELEMETRY to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / HTTPS; synchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-04`
**Required test name:** `Test_REL_PIPELINES_UC_04_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-04` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_04_Behaviour`.

## [REL-PIPELINES-UC-05] Implement Commit telemetry rollup tables
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-05`
**Description:** Pre-aggregates that keep dashboards off raw Iceberg scans.
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-05`
**Required test name:** `Test_REL_PIPELINES_UC_05_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-05` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_05_Behaviour`.

## [REL-PIPELINES-UC-06] Implement Read lambda and kappa outputs for comparison
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-06`
**Description:** Read lambda and kappa outputs for comparison from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-RECONCILE to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / HTTPS; synchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-06`
**Required test name:** `Test_REL_PIPELINES_UC_06_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-06` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_06_Behaviour`.

## [REL-PIPELINES-UC-07] Implement Commit maintenance metadata
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-07`
**Description:** Snapshot expiry, compaction and manifest rewrites commit through the catalog.
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-07`
**Required test name:** `Test_REL_PIPELINES_UC_07_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-07` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_07_Behaviour`.

## [REL-PIPELINES-UC-08] Implement Resolve observability tables via catalog
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-08`
**Description:** Replay reads through the catalog, not by path.
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-08`
**Required test name:** `Test_REL_PIPELINES_UC_08_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-08` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_08_Behaviour`.

## [REL-PIPELINES-UC-09] Implement Publish comparison metrics table
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-09`
**Description:** Gives the Grafana comparison dashboard a data source via the serving API.
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-09`
**Required test name:** `Test_REL_PIPELINES_UC_09_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-09` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_09_Behaviour`.

## [REL-SEMANTIC-SEMANTIC-01] Implement Read semantic model definitions
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SEMANTIC-SEMANTIC-01`
**Description:** Read semantic model definitions from SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE to SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS; via File; synchronous
**Required annotation:** `@arch-rel: REL-SEMANTIC-SEMANTIC-01`
**Required test name:** `Test_REL_SEMANTIC_SEMANTIC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SEMANTIC-SEMANTIC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SEMANTIC_SEMANTIC_01_Behaviour`.

## [REL-SEMANTIC-SPARK-01] Implement Execute metric expressions via Spark SQL
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SEMANTIC-SPARK-01`
**Description:** Ossie converters translate model formats; execution needs a real query engine over Iceberg.
**Required annotation:** `@arch-rel: REL-SEMANTIC-SPARK-01`
**Required test name:** `Test_REL_SEMANTIC_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SEMANTIC-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SEMANTIC_SPARK_01_Behaviour`.

## [REL-SEMANTIC-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SEMANTIC-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-SEMANTIC to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-SEMANTIC-TELEMETRY-01`
**Required test name:** `Test_REL_SEMANTIC_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SEMANTIC-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SEMANTIC_TELEMETRY_01_Behaviour`.

## [REL-SEMANTIC-UC-01] Implement Bind metrics to governed tables
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SEMANTIC-UC-01`
**Description:** Bind metrics to governed tables from SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / UC APIs; synchronous; classification: public: semantic definitions
**Required annotation:** `@arch-rel: REL-SEMANTIC-UC-01`
**Required test name:** `Test_REL_SEMANTIC_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SEMANTIC-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SEMANTIC_UC_01_Behaviour`.

## [REL-SEMANTIC-UC-02] Implement Verify bound tables exist
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SEMANTIC-UC-02`
**Description:** Verify bound tables exist from SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / HTTPS; synchronous
**Required annotation:** `@arch-rel: REL-SEMANTIC-UC-02`
**Required test name:** `Test_REL_SEMANTIC_UC_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SEMANTIC-UC-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SEMANTIC_UC_02_Behaviour`.

## [REL-SEMANTIC-VALIDATOR-01] Implement Validate Ossie models in CI
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SEMANTIC-VALIDATOR-01`
**Description:** Validate Ossie models in CI from SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR to SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS; via File; synchronous
**Required annotation:** `@arch-rel: REL-SEMANTIC-VALIDATOR-01`
**Required test name:** `Test_REL_SEMANTIC_VALIDATOR_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SEMANTIC-VALIDATOR-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SEMANTIC_VALIDATOR_01_Behaviour`.

## [REL-SERVING-LAKEHOUSE-01] Implement Read table files with vended credentials
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SERVING-LAKEHOUSE-01`
**Description:** Read table files with vended credentials from SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-SERVING-LAKEHOUSE-01`
**Required test name:** `Test_REL_SERVING_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SERVING-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SERVING_LAKEHOUSE_01_Behaviour`.

## [REL-SERVING-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SERVING-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-SERVING to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-SERVING-TELEMETRY-01`
**Required test name:** `Test_REL_SERVING_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SERVING-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SERVING_TELEMETRY_01_Behaviour`.

## [REL-SERVING-UC-01] Implement Resolve and query governed tables
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SERVING-UC-01`
**Description:** Resolve and query governed tables from SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / HTTPS; synchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-SERVING-UC-01`
**Required test name:** `Test_REL_SERVING_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SERVING-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SERVING_UC_01_Behaviour`.

## [REL-SPARK-KAFKA-01] Implement Read and write streams
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SPARK-KAFKA-01`
**Description:** Read and write streams from SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME to SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER; via Kafka wire protocol; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-SPARK-KAFKA-01`
**Required test name:** `Test_REL_SPARK_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SPARK-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SPARK_KAFKA_01_Behaviour`.

## [REL-SPARK-LAKEHOUSE-01] Implement Read and write table data files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SPARK-LAKEHOUSE-01`
**Description:** Storage credentials are vended by the catalog.
**Required annotation:** `@arch-rel: REL-SPARK-LAKEHOUSE-01`
**Required test name:** `Test_REL_SPARK_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SPARK-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SPARK_LAKEHOUSE_01_Behaviour`.

## [REL-SPARK-SPARK-01] Implement Submit submitted jobs to the cluster
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SPARK-SPARK-01`
**Description:** Submit submitted jobs to the cluster from SYS-DATA-PLATFORM.CNT-SPARK.CMP-LIVY to SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME; via Spark internal RPC; synchronous
**Required annotation:** `@arch-rel: REL-SPARK-SPARK-01`
**Required test name:** `Test_REL_SPARK_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SPARK-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SPARK_SPARK_01_Behaviour`.

## [REL-SPARK-SPARK-02] Implement Execute decoupled sessions on the cluster
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SPARK-SPARK-02`
**Description:** Execute decoupled sessions on the cluster from SYS-DATA-PLATFORM.CNT-SPARK.CMP-CONNECT to SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME; via Spark internal RPC; synchronous
**Required annotation:** `@arch-rel: REL-SPARK-SPARK-02`
**Required test name:** `Test_REL_SPARK_SPARK_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SPARK-SPARK-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SPARK_SPARK_02_Behaviour`.

## [REL-SPARK-SPARK-03] Implement Execute JDBC queries on the cluster
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SPARK-SPARK-03`
**Description:** Execute JDBC queries on the cluster from SYS-DATA-PLATFORM.CNT-SPARK.CMP-STH to SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME; via Spark internal RPC; synchronous
**Required annotation:** `@arch-rel: REL-SPARK-SPARK-03`
**Required test name:** `Test_REL_SPARK_SPARK_03_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SPARK-SPARK-03` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SPARK_SPARK_03_Behaviour`.

## [REL-SPARK-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SPARK-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-SPARK to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-SPARK-TELEMETRY-01`
**Required test name:** `Test_REL_SPARK_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SPARK-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SPARK_TELEMETRY_01_Behaviour`.

## [REL-SPARK-UC-01] Implement Resolve and commit tables via Iceberg REST
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SPARK-UC-01`
**Description:** Resolve and commit tables via Iceberg REST from SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME to SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI; via Iceberg REST / HTTPS; synchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-SPARK-UC-01`
**Required test name:** `Test_REL_SPARK_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SPARK-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SPARK_UC_01_Behaviour`.

## [REL-TELEMETRY-KAFKA-01] Implement Export telemetry envelopes
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-TELEMETRY-KAFKA-01`
**Description:** Export telemetry envelopes from SYS-DATA-PLATFORM.CNT-TELEMETRY.CMP-COLLECTOR to SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER; via Kafka wire protocol; asynchronous; classification: internal: telemetry; resilience: Persistent file-backed buffer with retry until durable; no drop-oldest by design
**Required annotation:** `@arch-rel: REL-TELEMETRY-KAFKA-01`
**Required test name:** `Test_REL_TELEMETRY_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-TELEMETRY-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_TELEMETRY_KAFKA_01_Behaviour`.

## [REL-TLC-INGEST-01] Implement Provide public trip datasets
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-TLC-INGEST-01`
**Description:** The single upstream source: TLC parquet batch history and the replayed live-trip feed defined in DEC-DP-006.
**Required annotation:** `@arch-rel: REL-TLC-INGEST-01`
**Required test name:** `Test_REL_TLC_INGEST_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-TLC-INGEST-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_TLC_INGEST_01_Behaviour`.

## [REL-UC-IDP-01] Implement Exchange and verify identity tokens
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-UC-IDP-01`
**Description:** UC authenticates users against the OIDC provider as the prerequisite for enabling authorization (DEC-DP-014).
**Required annotation:** `@arch-rel: REL-UC-IDP-01`
**Required test name:** `Test_REL_UC_IDP_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-UC-IDP-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_UC_IDP_01_Behaviour`.

## [REL-UC-LAKEHOUSE-01] Implement Manage metadata and vend storage credentials
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-UC-LAKEHOUSE-01`
**Description:** Manage metadata and vend storage credentials from SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; synchronous; classification: internal: table metadata
**Required annotation:** `@arch-rel: REL-UC-LAKEHOUSE-01`
**Required test name:** `Test_REL_UC_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-UC-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_UC_LAKEHOUSE_01_Behaviour`.

## [REL-UC-TELEMETRY-01] Implement Export logs and metrics
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-UC-TELEMETRY-01`
**Description:** UC server logs (the access-audit source in the reference phase, DEC-DP-014) and metrics ride the telemetry stream.
**Required annotation:** `@arch-rel: REL-UC-TELEMETRY-01`
**Required test name:** `Test_REL_UC_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-UC-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_UC_TELEMETRY_01_Behaviour`.

## [REL-UC-UC-01] Implement Enforce privileges on every request
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-UC-UC-01`
**Description:** Enforce privileges on every request from SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI to SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ; via In-process; synchronous
**Required annotation:** `@arch-rel: REL-UC-UC-01`
**Required test name:** `Test_REL_UC_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-UC-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_UC_UC_01_Behaviour`.

## [REL-UC-UC-02] Implement Persist catalog metadata
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-UC-UC-02`
**Description:** Persist catalog metadata from SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI to SYS-DATA-PLATFORM.CNT-UC.CMP-DB; via PostgreSQL wire / SQL; synchronous; classification: internal: table metadata
**Required annotation:** `@arch-rel: REL-UC-UC-02`
**Required test name:** `Test_REL_UC_UC_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-UC-UC-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_UC_UC_02_Behaviour`.

