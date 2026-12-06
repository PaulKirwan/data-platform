# D4 Work Breakdown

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

## [SYS-DATA-PLATFORM.CNT-METRICS] Implement Metrics Store
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-METRICS`
**Description:** Prometheus time-series store scraping platform metrics endpoints (the serving API's /metrics) and answering dashboard queries. Used as Grafana's core datasource so dashboards do not depend on plugin frontend bundles.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-METRICS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-METRICS` to the implementation.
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

## [SYS-DATA-PLATFORM.CNT-METRICS.CMP-TSDB] Implement Time-series Database
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-METRICS.CMP-TSDB`
**Description:** Scrapes and stores the platform's gauge metrics with 10s resolution.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-METRICS.CMP-TSDB`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-METRICS.CMP-TSDB` to the implementation.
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

## [REL-GRAFANA-METRICS-01] Implement Query platform metrics
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-GRAFANA-METRICS-01`
**Description:** Query platform metrics from SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DASHBOARDS to SYS-DATA-PLATFORM.CNT-METRICS.CMP-TSDB; via Prometheus HTTP API; synchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-GRAFANA-METRICS-01`
**Required test name:** `Test_REL_GRAFANA_METRICS_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-GRAFANA-METRICS-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_GRAFANA_METRICS_01_Behaviour`.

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

## [REL-METRICS-SERVING-01] Implement Scrape platform metrics
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-METRICS-SERVING-01`
**Description:** Pull-based scrape of the serving API's /metrics endpoint every 10 seconds.
**Required annotation:** `@arch-rel: REL-METRICS-SERVING-01`
**Required test name:** `Test_REL_METRICS_SERVING_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-METRICS-SERVING-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_METRICS_SERVING_01_Behaviour`.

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

