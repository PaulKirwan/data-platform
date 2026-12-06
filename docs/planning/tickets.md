# D4 Work Breakdown

## D4-T-64259F32 — [SYS-DATA-PLATFORM.CNT-FLINK] Implement Stream Processing (Flink)
**Ticket ID:** `D4-T-64259F32`
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-FLINK`
**Description:** Apache Flink: stateful stream-processing engine used as the alternative to Spark Structured Streaming for the kappa engine comparison (separate kappa_flink schema). Checkpointing on the bind-mounted checkpoints tree; commits Iceberg tables through the Unity Catalog REST surface.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-FLINK`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-FLINK` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-64259F32` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-C80A295D — [SYS-DATA-PLATFORM.CNT-IDP] Implement Identity Provider
**Ticket ID:** `D4-T-C80A295D`
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-IDP`
**Description:** Dex OIDC provider issuing identities for services; persons reach governed data through front-door service identities in phase 1, with per-person end-user context propagation as the upgrade path (DEC-DP-014). The prerequisite for Unity Catalog authorization: UC users authenticate with the IdP and exchange tokens at /auth/tokens. Tokens and client secrets live in git-ignored env files; TLS is the upgrade path.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-IDP`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-IDP` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-C80A295D` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-21194E35 — [SYS-DATA-PLATFORM.CNT-KYUUBI] Implement SQL Gateway
**Ticket ID:** `D4-T-21194E35`
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KYUUBI`
**Description:** Apache Kyuubi: multi-tenant JDBC/ODBC and REST SQL gateway over pooled Spark SQL engines. In the reference phase the engine pool runs the Spark 3.5 generation, so this path serves external and static-credential tables; the Spark Thrift Server on the 4.1 generation remains the governed JDBC path for catalog-managed tables with vended credentials until Kyuubi supports the Spark 4 engine (DEC-DP-019). ZooKeeper-based HA is the production topology; the laptop reference runs single-instance without engine discovery.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KYUUBI`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KYUUBI` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-21194E35` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-43A102A0 — [SYS-DATA-PLATFORM.CNT-ORCH] Implement Orchestration
**Ticket ID:** `D4-T-43A102A0`
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-ORCH`
**Description:** Scheduler and dependency manager for all batch and maintenance workloads: lambda batch layer, telemetry rollups, reconciliation, Iceberg maintenance, replay windows and ontology rebuilds. Owns schedules, retries and SLAs (see DEC-DP-010). Dagster metadata (DAGSTER_HOME SQLite) is a bind-mounted durable store (data/orch/) in the DEC-DP-009 inventory.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-ORCH`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-ORCH` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-43A102A0` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-8542A192 — [SYS-DATA-PLATFORM.CNT-PORTAL] Implement Platform Portal
**Ticket ID:** `D4-T-8542A192`
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PORTAL`
**Description:** Unified, loopback-only landing page and read-only configuration registry. The landing page presents the system overview from the D4 sidecar with navigation to every UI and API; the configuration registry shows per-container compose configuration (environment keys with values redacted), sidecar metadata and the pinned version matrix. Designed to grow into a control plane: the CONTROL component will trigger jobs and drills once RBAC (IdP phase, DEC-DP-018) exists.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PORTAL`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PORTAL` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-8542A192` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-5E3A8596 — [SYS-DATA-PLATFORM.CNT-FLINK.CMP-KAPPA-JOB] Implement Flink Kappa Job
**Ticket ID:** `D4-T-5E3A8596`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-FLINK.CMP-KAPPA-JOB`
**Description:** Consumes trips.raw and writes kappa_flink.trips so Spark and Flink streaming results are compared by the three-way reconciliation job (DEC-DP-019).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-FLINK.CMP-KAPPA-JOB`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-FLINK.CMP-KAPPA-JOB` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-5E3A8596` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-2753C3A1 — [SYS-DATA-PLATFORM.CNT-FLINK.CMP-RUNTIME] Implement Flink Cluster
**Ticket ID:** `D4-T-2753C3A1`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-FLINK.CMP-RUNTIME`
**Description:** JobManager and TaskManagers executing streaming jobs with checkpointing and exactly-once state.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-FLINK.CMP-RUNTIME`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-FLINK.CMP-RUNTIME` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-2753C3A1` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-B83B13F0 — [SYS-DATA-PLATFORM.CNT-IDP.CMP-OIDC] Implement OIDC Provider
**Ticket ID:** `D4-T-B83B13F0`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-IDP.CMP-OIDC`
**Description:** Issues and verifies OIDC identity tokens. In phase 1 every service holds a distinct identity so UC grants are per service user; persons act through front-door service identities until end-user context propagation lands.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-IDP.CMP-OIDC`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-IDP.CMP-OIDC` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-B83B13F0` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-E38FE218 — [SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY] Implement Apicurio Registry
**Ticket ID:** `D4-T-E38FE218`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY`
**Description:** Schema registry (Apicurio, Apache-2.0) enforcing trip-event schema compatibility for producers. Consumer-side enforcement and registration of the JSON telemetry envelope are the upgrade path (the telemetry envelope is JSON per docs/telemetry-schema.md).
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-E38FE218` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-C9959D7E — [SYS-DATA-PLATFORM.CNT-KYUUBI.CMP-ENGINE-POOL] Implement Shared Engine Pool
**Ticket ID:** `D4-T-C9959D7E`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KYUUBI.CMP-ENGINE-POOL`
**Description:** Long-lived Spark SQL engines shared across sessions for fast, isolated multi-tenant query serving.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KYUUBI.CMP-ENGINE-POOL`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KYUUBI.CMP-ENGINE-POOL` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-C9959D7E` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-CD834A74 — [SYS-DATA-PLATFORM.CNT-KYUUBI.CMP-SERVER] Implement Kyuubi Server
**Ticket ID:** `D4-T-CD834A74`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KYUUBI.CMP-SERVER`
**Description:** Authenticates clients, serves Thrift/JDBC and REST endpoints, and routes sessions to pooled engines.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KYUUBI.CMP-SERVER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KYUUBI.CMP-SERVER` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-CD834A74` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-262CDDA0 — [SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER] Implement Job Scheduler
**Ticket ID:** `D4-T-262CDDA0`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`
**Description:** Defines schedules, dependencies, retries and SLAs for every Spark job; triggers Livy submissions and rebuilds.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-262CDDA0` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-83C6734F — [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-EXPORTS] Implement Gold Export Publisher
**Ticket ID:** `D4-T-83C6734F`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-EXPORTS`
**Description:** Publishes BI-facing external Iceberg exports (exports.trips_by_vendor and siblings) of the Gold views and registers them in the catalog as external tables with static credentials. Each export carries a DEC-DP-015 data-product contract; this set is Kyuubi's served-table surface in the reference phase.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-EXPORTS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-EXPORTS` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-83C6734F` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-341619A8 — [SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONFIG] Implement Configuration Registry
**Ticket ID:** `D4-T-341619A8`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONFIG`
**Description:** Read-only view of every container's compose configuration (images, profiles, ports, environment KEYS only - values redacted), sidecar metadata and the version matrix; exposes JSON for future tooling.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONFIG`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONFIG` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-341619A8` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-C9D662F4 — [SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONTROL] Implement Control Plane
**Ticket ID:** `D4-T-C9D662F4`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONTROL`
**Description:** Future capability: start/stop services, trigger pipeline runs and chaos drills through the orchestrator and chaos harness APIs, gated by IdP/RBAC (DEC-DP-018). Read-only until that phase lands.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONTROL`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONTROL` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-C9D662F4` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-FE6ED62A — [SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW] Implement Landing Page
**Ticket ID:** `D4-T-FE6ED62A`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW`
**Description:** Serves the system overview (live counts and status from the architecture sidecar) plus navigation cards for Grafana, Jupyter, the object-store console and the platform API docs.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-FE6ED62A` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-F833CF49 — [SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ] Implement Governance and ACLs
**Ticket ID:** `D4-T-F833CF49`
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ`
**Description:** UC privilege model enforced on every catalog request (server.authorization=enable). Identities come from Dex OIDC (CNT-IDP), exchanged at /auth/tokens; every service runs as its own UC user with credentials from git-ignored env files (DEC-DP-014). UC OSS provides no audit-log facility; access auditing is limited to captured server logs, with a full audit facility as the upgrade path.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ` to the implementation.
- [ ] Add a test referencing the ID.
- [ ] Replace `D4-T-F833CF49` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-64384CAB — [REL-AGENT-SEMANTIC-01] Implement Fetch AI-ready semantic context
**Ticket ID:** `D4-T-64384CAB`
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
- [ ] Replace `D4-T-64384CAB` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-79302981 — [REL-AGENTS-IDP-01] Implement Obtain read-only service identity
**Ticket ID:** `D4-T-79302981`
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
- [ ] Replace `D4-T-79302981` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-99703624 — [REL-AGENTS-KAFKA-02] Implement Consume findings stream
**Ticket ID:** `D4-T-99703624`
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
- [ ] Replace `D4-T-99703624` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-E3A4F781 — [REL-AGENTS-SPARK-01] Implement Interrogate tables via Spark SQL
**Ticket ID:** `D4-T-E3A4F781`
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
- [ ] Replace `D4-T-E3A4F781` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-6DDBBEC9 — [REL-AGENTS-TELEMETRY-01] Implement Export OTLP logs, metrics, traces and agent action audit
**Ticket ID:** `D4-T-6DDBBEC9`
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
- [ ] Replace `D4-T-6DDBBEC9` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-C0FDCE9C — [REL-AGENTS-UC-01] Implement Read findings and telemetry for evaluation
**Ticket ID:** `D4-T-C0FDCE9C`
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
- [ ] Replace `D4-T-C0FDCE9C` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-C9BEF699 — [REL-ANALYST-PORTAL-01] Implement Open the platform portal
**Ticket ID:** `D4-T-C9BEF699`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ANALYST-PORTAL-01`
**Description:** Open the platform portal from PER-ANALYST to SYS-DATA-PLATFORM.CNT-PORTAL; via HTTPS; synchronous
**Required annotation:** `@arch-rel: REL-ANALYST-PORTAL-01`
**Required test name:** `Test_REL_ANALYST_PORTAL_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ANALYST-PORTAL-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ANALYST_PORTAL_01_Behaviour`.
- [ ] Replace `D4-T-C9BEF699` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-EA158618 — [REL-BI-KYUUBI-01] Implement Query governed tables over JDBC/ODBC
**Ticket ID:** `D4-T-EA158618`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-BI-KYUUBI-01`
**Description:** Reference phase: multi-tenant JDBC over the external BI export tables (exports.*) with static credentials. Governed managed-table JDBC stays on the 4.1 Thrift Server (DEC-DP-019) until the Spark 4 engine lands, at which point Kyuubi becomes the governed path.
**Required annotation:** `@arch-rel: REL-BI-KYUUBI-01`
**Required test name:** `Test_REL_BI_KYUUBI_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-BI-KYUUBI-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_BI_KYUUBI_01_Behaviour`.
- [ ] Replace `D4-T-EA158618` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-A4B71B5F — [REL-CHAOS-LAKEHOUSE-01] Implement Crash, lose disks and restore for recovery drills
**Ticket ID:** `D4-T-A4B71B5F`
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
- [ ] Replace `D4-T-A4B71B5F` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-4327FF48 — [REL-CHAOS-ORCH-01] Implement Crash and restart for recovery drills
**Ticket ID:** `D4-T-4327FF48`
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
- [ ] Replace `D4-T-4327FF48` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-3252C5BE — [REL-CHAOS-SPARK-01] Implement Crash and restart for recovery drills
**Ticket ID:** `D4-T-3252C5BE`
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
- [ ] Replace `D4-T-3252C5BE` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-677BEC33 — [REL-CHAOS-TELEMETRY-01] Implement Export OTLP drill evidence
**Ticket ID:** `D4-T-677BEC33`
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
- [ ] Replace `D4-T-677BEC33` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-C12D27A4 — [REL-DEV-PORTAL-01] Implement Open the platform portal
**Ticket ID:** `D4-T-C12D27A4`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-DEV-PORTAL-01`
**Description:** Open the platform portal from PER-DEV to SYS-DATA-PLATFORM.CNT-PORTAL; via HTTPS; synchronous
**Required annotation:** `@arch-rel: REL-DEV-PORTAL-01`
**Required test name:** `Test_REL_DEV_PORTAL_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-DEV-PORTAL-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_DEV_PORTAL_01_Behaviour`.
- [ ] Replace `D4-T-C12D27A4` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-D5B8014F — [REL-DEV-SEMANTIC-01] Implement Author Ossie semantic models
**Ticket ID:** `D4-T-D5B8014F`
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
- [ ] Replace `D4-T-D5B8014F` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-6200F3AC — [REL-ENG-CHAOS-01] Implement Trigger recovery drills
**Ticket ID:** `D4-T-6200F3AC`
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
- [ ] Replace `D4-T-6200F3AC` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-D1D9491A — [REL-ENG-ONTOLOGY-01] Implement Curate ontology relations
**Ticket ID:** `D4-T-D1D9491A`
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
- [ ] Replace `D4-T-D1D9491A` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-92C8EFBA — [REL-ENG-PORTAL-01] Implement Open the platform portal
**Ticket ID:** `D4-T-92C8EFBA`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ENG-PORTAL-01`
**Description:** Open the platform portal from PER-ENG to SYS-DATA-PLATFORM.CNT-PORTAL; via HTTPS; synchronous
**Required annotation:** `@arch-rel: REL-ENG-PORTAL-01`
**Required test name:** `Test_REL_ENG_PORTAL_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ENG-PORTAL-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ENG_PORTAL_01_Behaviour`.
- [ ] Replace `D4-T-92C8EFBA` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-42AC191D — [REL-EVENTAPPS-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-42AC191D`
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
- [ ] Replace `D4-T-42AC191D` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-EFC1E859 — [REL-FLINK-KAFKA-01] Implement Consume event streams (Flink kappa)
**Ticket ID:** `D4-T-EFC1E859`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-FLINK-KAFKA-01`
**Description:** Consume event streams (Flink kappa) from SYS-DATA-PLATFORM.CNT-FLINK.CMP-KAPPA-JOB to SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER; via Kafka wire protocol; asynchronous; classification: public: open data replayed
**Required annotation:** `@arch-rel: REL-FLINK-KAFKA-01`
**Required test name:** `Test_REL_FLINK_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-FLINK-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_FLINK_KAFKA_01_Behaviour`.
- [ ] Replace `D4-T-EFC1E859` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-7DCDCBCF — [REL-FLINK-LAKEHOUSE-01] Implement Write table files and checkpoints
**Ticket ID:** `D4-T-7DCDCBCF`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-FLINK-LAKEHOUSE-01`
**Description:** Write table files and checkpoints from SYS-DATA-PLATFORM.CNT-FLINK.CMP-KAPPA-JOB to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-FLINK-LAKEHOUSE-01`
**Required test name:** `Test_REL_FLINK_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-FLINK-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_FLINK_LAKEHOUSE_01_Behaviour`.
- [ ] Replace `D4-T-7DCDCBCF` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-9D2CD440 — [REL-FLINK-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-9D2CD440`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-FLINK-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-FLINK to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-FLINK-TELEMETRY-01`
**Required test name:** `Test_REL_FLINK_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-FLINK-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_FLINK_TELEMETRY_01_Behaviour`.
- [ ] Replace `D4-T-9D2CD440` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-98CF5F7C — [REL-FLINK-UC-01] Implement Commit tables via Iceberg REST
**Ticket ID:** `D4-T-98CF5F7C`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-FLINK-UC-01`
**Description:** Flink's Iceberg connector commits to the kappa_flink schema through the catalog.
**Required annotation:** `@arch-rel: REL-FLINK-UC-01`
**Required test name:** `Test_REL_FLINK_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-FLINK-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_FLINK_UC_01_Behaviour`.
- [ ] Replace `D4-T-98CF5F7C` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-4C1E5962 — [REL-GRAFANA-GRAFANA-01] Implement Fire alert webhooks at the bridge
**Ticket ID:** `D4-T-4C1E5962`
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
- [ ] Replace `D4-T-4C1E5962` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-D2D9AE99 — [REL-GRAFANA-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-D2D9AE99`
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
- [ ] Replace `D4-T-D2D9AE99` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-7512EAAF — [REL-IDP-TELEMETRY-01] Implement Export OTLP logs and metrics
**Ticket ID:** `D4-T-7512EAAF`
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
- [ ] Replace `D4-T-7512EAAF` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-C80D59E2 — [REL-INGEST-KAFKA-02] Implement Feed replayed trips to the producer
**Ticket ID:** `D4-T-C80D59E2`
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
- [ ] Replace `D4-T-C80D59E2` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-3E0751B6 — [REL-INGEST-LAKEHOUSE-01] Implement Write Bronze trip files
**Ticket ID:** `D4-T-3E0751B6`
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
- [ ] Replace `D4-T-3E0751B6` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-B2D53F06 — [REL-INGEST-LAKEHOUSE-03] Implement Read Bronze to rebuild event windows
**Ticket ID:** `D4-T-B2D53F06`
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
- [ ] Replace `D4-T-B2D53F06` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-13194EEC — [REL-INGEST-REGISTRY-01] Implement Validate against registered schemas
**Ticket ID:** `D4-T-13194EEC`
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
- [ ] Replace `D4-T-13194EEC` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-5CAEECFB — [REL-INGEST-REGISTRY-02] Implement Resolve trip schemas
**Ticket ID:** `D4-T-5CAEECFB`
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
- [ ] Replace `D4-T-5CAEECFB` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-7BC95DEB — [REL-INGEST-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-7BC95DEB`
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
- [ ] Replace `D4-T-7BC95DEB` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-00F2A99C — [REL-INGEST-UC-01] Implement Commit Bronze batch loads
**Ticket ID:** `D4-T-00F2A99C`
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
- [ ] Replace `D4-T-00F2A99C` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-605C9C45 — [REL-KAFKA-TELEMETRY-01] Implement Export broker logs and metrics
**Ticket ID:** `D4-T-605C9C45`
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
- [ ] Replace `D4-T-605C9C45` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-161E4392 — [REL-KYUUBI-FLINK-01] Implement Front Flink SQL engines (experimental)
**Ticket ID:** `D4-T-161E4392`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-KYUUBI-FLINK-01`
**Description:** Optional unified SQL surface over Flink engines; upstream support is experimental, tracked as an exploration item.
**Required annotation:** `@arch-rel: REL-KYUUBI-FLINK-01`
**Required test name:** `Test_REL_KYUUBI_FLINK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-KYUUBI-FLINK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_KYUUBI_FLINK_01_Behaviour`.
- [ ] Replace `D4-T-161E4392` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-4B24469E — [REL-KYUUBI-KYUUBI-01] Implement Manage pooled engines
**Ticket ID:** `D4-T-4B24469E`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-KYUUBI-KYUUBI-01`
**Description:** The server launches, shares and recycles Spark SQL engines from the pool.
**Required annotation:** `@arch-rel: REL-KYUUBI-KYUUBI-01`
**Required test name:** `Test_REL_KYUUBI_KYUUBI_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-KYUUBI-KYUUBI-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_KYUUBI_KYUUBI_01_Behaviour`.
- [ ] Replace `D4-T-4B24469E` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-B2C88A21 — [REL-KYUUBI-SPARK-01] Implement Launch and pool Spark SQL engines
**Ticket ID:** `D4-T-B2C88A21`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-KYUUBI-SPARK-01`
**Description:** Kyuubi submits 3.5-generation engine applications to the Spark runtime and proxies SQL sessions to them; the external exports.* tables are its served set, while catalog-managed tables stay on the 4.1 Thrift Server (DEC-DP-019).
**Required annotation:** `@arch-rel: REL-KYUUBI-SPARK-01`
**Required test name:** `Test_REL_KYUUBI_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-KYUUBI-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_KYUUBI_SPARK_01_Behaviour`.
- [ ] Replace `D4-T-B2C88A21` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-DBDB94D1 — [REL-KYUUBI-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-DBDB94D1`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-KYUUBI-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-KYUUBI to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-KYUUBI-TELEMETRY-01`
**Required test name:** `Test_REL_KYUUBI_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-KYUUBI-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_KYUUBI_TELEMETRY_01_Behaviour`.
- [ ] Replace `D4-T-DBDB94D1` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-CDFD4F8C — [REL-LAKEHOUSE-TELEMETRY-01] Implement Export object-store logs and metrics
**Ticket ID:** `D4-T-CDFD4F8C`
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
- [ ] Replace `D4-T-CDFD4F8C` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-61ACF7C6 — [REL-METRICS-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-61ACF7C6`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-METRICS-TELEMETRY-01`
**Description:** Export OTLP logs, metrics, traces from SYS-DATA-PLATFORM.CNT-METRICS to SYS-DATA-PLATFORM.CNT-TELEMETRY; via OTLP/gRPC; asynchronous; classification: internal: telemetry
**Required annotation:** `@arch-rel: REL-METRICS-TELEMETRY-01`
**Required test name:** `Test_REL_METRICS_TELEMETRY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-METRICS-TELEMETRY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_METRICS_TELEMETRY_01_Behaviour`.
- [ ] Replace `D4-T-61ACF7C6` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-D67DFB77 — [REL-NOTEBOOKS-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-D67DFB77`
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
- [ ] Replace `D4-T-D67DFB77` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-86F4D607 — [REL-ONTOLOGY-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-86F4D607`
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
- [ ] Replace `D4-T-86F4D607` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-6DCAD1CD — [REL-ORCH-ONTOLOGY-01] Implement Trigger ontology rebuilds
**Ticket ID:** `D4-T-6DCAD1CD`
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
- [ ] Replace `D4-T-6DCAD1CD` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-858B9386 — [REL-ORCH-SPARK-01] Implement Submit scheduled jobs
**Ticket ID:** `D4-T-858B9386`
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
- [ ] Replace `D4-T-858B9386` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-29E7ADA5 — [REL-ORCH-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-29E7ADA5`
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
- [ ] Replace `D4-T-29E7ADA5` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-5C5B184E — [REL-PIPELINES-LAKEHOUSE-08] Implement Write export files
**Ticket ID:** `D4-T-5C5B184E`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-LAKEHOUSE-08`
**Description:** Write export files from SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-EXPORTS to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via S3 API; asynchronous; classification: internal: derived data
**Required annotation:** `@arch-rel: REL-PIPELINES-LAKEHOUSE-08`
**Required test name:** `Test_REL_PIPELINES_LAKEHOUSE_08_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-LAKEHOUSE-08` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_LAKEHOUSE_08_Behaviour`.
- [ ] Replace `D4-T-5C5B184E` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-8B705D7D — [REL-PIPELINES-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-8B705D7D`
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
- [ ] Replace `D4-T-8B705D7D` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-2326681C — [REL-PIPELINES-UC-10] Implement Register external export tables
**Ticket ID:** `D4-T-2326681C`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-10`
**Description:** Creates exports.* external tables (storage_location under the platform export prefix) with DEC-DP-015 contracts.
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-10`
**Required test name:** `Test_REL_PIPELINES_UC_10_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-10` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_10_Behaviour`.
- [ ] Replace `D4-T-2326681C` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-9C3407D5 — [REL-PORTAL-CHAOS-01] Implement Run recovery drills (future control plane)
**Ticket ID:** `D4-T-9C3407D5`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PORTAL-CHAOS-01`
**Description:** Control-plane action, enabled after the IdP/RBAC phase.
**Required annotation:** `@arch-rel: REL-PORTAL-CHAOS-01`
**Required test name:** `Test_REL_PORTAL_CHAOS_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PORTAL-CHAOS-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PORTAL_CHAOS_01_Behaviour`.
- [ ] Replace `D4-T-9C3407D5` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-0CF1E0E1 — [REL-PORTAL-GRAFANA-01] Implement Link to dashboards
**Ticket ID:** `D4-T-0CF1E0E1`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PORTAL-GRAFANA-01`
**Description:** Link to dashboards from SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW to SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DASHBOARDS; via HTTPS (navigation); synchronous
**Required annotation:** `@arch-rel: REL-PORTAL-GRAFANA-01`
**Required test name:** `Test_REL_PORTAL_GRAFANA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PORTAL-GRAFANA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PORTAL_GRAFANA_01_Behaviour`.
- [ ] Replace `D4-T-0CF1E0E1` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-ED7FA285 — [REL-PORTAL-LAKEHOUSE-01] Implement Link to the object-store console
**Ticket ID:** `D4-T-ED7FA285`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PORTAL-LAKEHOUSE-01`
**Description:** Link to the object-store console from SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW to SYS-DATA-PLATFORM.CNT-LAKEHOUSE; via HTTPS (navigation); synchronous
**Required annotation:** `@arch-rel: REL-PORTAL-LAKEHOUSE-01`
**Required test name:** `Test_REL_PORTAL_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PORTAL-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PORTAL_LAKEHOUSE_01_Behaviour`.
- [ ] Replace `D4-T-ED7FA285` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-3468C7D7 — [REL-PORTAL-NOTEBOOKS-01] Implement Link to notebooks
**Ticket ID:** `D4-T-3468C7D7`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PORTAL-NOTEBOOKS-01`
**Description:** Link to notebooks from SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW to SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER; via HTTPS (navigation); synchronous
**Required annotation:** `@arch-rel: REL-PORTAL-NOTEBOOKS-01`
**Required test name:** `Test_REL_PORTAL_NOTEBOOKS_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PORTAL-NOTEBOOKS-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PORTAL_NOTEBOOKS_01_Behaviour`.
- [ ] Replace `D4-T-3468C7D7` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-E95B41BB — [REL-PORTAL-ONTOLOGY-01] Implement Link to ontology API docs
**Ticket ID:** `D4-T-E95B41BB`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PORTAL-ONTOLOGY-01`
**Description:** Link to ontology API docs from SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW to SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH; via HTTPS (navigation); synchronous
**Required annotation:** `@arch-rel: REL-PORTAL-ONTOLOGY-01`
**Required test name:** `Test_REL_PORTAL_ONTOLOGY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PORTAL-ONTOLOGY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PORTAL_ONTOLOGY_01_Behaviour`.
- [ ] Replace `D4-T-E95B41BB` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-F3C55407 — [REL-PORTAL-ORCH-01] Implement Trigger scheduled jobs (future control plane)
**Ticket ID:** `D4-T-F3C55407`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PORTAL-ORCH-01`
**Description:** Control-plane action, enabled after the IdP/RBAC phase.
**Required annotation:** `@arch-rel: REL-PORTAL-ORCH-01`
**Required test name:** `Test_REL_PORTAL_ORCH_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PORTAL-ORCH-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PORTAL_ORCH_01_Behaviour`.
- [ ] Replace `D4-T-F3C55407` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-0AACA96F — [REL-PORTAL-SEMANTIC-01] Implement Link to semantic API docs
**Ticket ID:** `D4-T-0AACA96F`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PORTAL-SEMANTIC-01`
**Description:** Link to semantic API docs from SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW to SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE; via HTTPS (navigation); synchronous
**Required annotation:** `@arch-rel: REL-PORTAL-SEMANTIC-01`
**Required test name:** `Test_REL_PORTAL_SEMANTIC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PORTAL-SEMANTIC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PORTAL_SEMANTIC_01_Behaviour`.
- [ ] Replace `D4-T-0AACA96F` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-D9FD38A2 — [REL-PORTAL-SERVING-01] Implement Link to curated-data API docs
**Ticket ID:** `D4-T-D9FD38A2`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PORTAL-SERVING-01`
**Description:** Link to curated-data API docs from SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW to SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI; via HTTPS (navigation); synchronous
**Required annotation:** `@arch-rel: REL-PORTAL-SERVING-01`
**Required test name:** `Test_REL_PORTAL_SERVING_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PORTAL-SERVING-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PORTAL_SERVING_01_Behaviour`.
- [ ] Replace `D4-T-D9FD38A2` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-BF542EC1 — [REL-SEMANTIC-SPARK-01] Implement Execute metric expressions via Spark SQL
**Ticket ID:** `D4-T-BF542EC1`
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
- [ ] Replace `D4-T-BF542EC1` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-CAE6AEF0 — [REL-SEMANTIC-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-CAE6AEF0`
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
- [ ] Replace `D4-T-CAE6AEF0` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-171824E1 — [REL-SEMANTIC-UC-02] Implement Verify bound tables exist
**Ticket ID:** `D4-T-171824E1`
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
- [ ] Replace `D4-T-171824E1` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-65D99F05 — [REL-SERVING-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-65D99F05`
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
- [ ] Replace `D4-T-65D99F05` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-245EBE05 — [REL-SPARK-TELEMETRY-01] Implement Export OTLP logs, metrics, traces
**Ticket ID:** `D4-T-245EBE05`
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
- [ ] Replace `D4-T-245EBE05` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-ABA26BD9 — [REL-TLC-INGEST-01] Implement Provide public trip datasets
**Ticket ID:** `D4-T-ABA26BD9`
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
- [ ] Replace `D4-T-ABA26BD9` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-70C19FB6 — [REL-UC-IDP-01] Implement Exchange and verify identity tokens
**Ticket ID:** `D4-T-70C19FB6`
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
- [ ] Replace `D4-T-70C19FB6` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-6A6FA75D — [REL-UC-TELEMETRY-01] Implement Export logs and metrics
**Ticket ID:** `D4-T-6A6FA75D`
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
- [ ] Replace `D4-T-6A6FA75D` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-9C54EE3A — [REL-UC-UC-01] Implement Enforce privileges on every request
**Ticket ID:** `D4-T-9C54EE3A`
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
- [ ] Replace `D4-T-9C54EE3A` with the tracker ticket ID in `plan_refs` when filed.

