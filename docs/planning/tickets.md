# D4 Work Breakdown

## [SYS-DATA-PLATFORM.CNT-EVENTAPPS] Implement Event-Driven Applications
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-EVENTAPPS`
**Description:** Traditional microservices triggered by messages on the event bus and publishing their own processed events.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-INGEST] Implement Ingestion Gateway
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-INGEST`
**Description:** Receives domain events and files from upstream systems and publishes them to Kafka.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-KAFKA] Implement Event Streaming
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KAFKA`
**Description:** Apache Kafka event bus carrying raw and processed domain events.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-LAKEHOUSE] Implement Iceberg Lakehouse
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-LAKEHOUSE`
**Description:** S3-compatible object store holding Apache Iceberg table data and metadata files.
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

## [SYS-DATA-PLATFORM.CNT-PIPELINES] Implement Data Pipelines
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES`
**Description:** Spark workloads implementing the architectural patterns under study: lambda (batch + speed) and kappa.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SEMANTIC] Implement Semantic Layer
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SEMANTIC`
**Description:** Apache Ossie semantic models providing one governed definition of metrics and dimensions for BI tools and AI agents.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SERVING] Implement Query Serving App
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SERVING`
**Description:** Traditional application exposing curated data products over REST to end users.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SERVING`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SERVING` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SPARK] Implement Spark Compute
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SPARK`
**Description:** Apache Spark runtime exposing every open access path: cluster runtime, Livy REST job server, Spark Connect server.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-UC] Implement Unity Catalog
**Type:** Epic
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-UC`
**Description:** OSS Unity Catalog providing governance, ACLs, and the Iceberg REST Catalog API over the lakehouse.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-UC`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-UC` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER] Implement Event Consumer Services
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER`
**Description:** Message-triggered microservices reacting to domain events.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-INGEST.CMP-PRODUCER] Implement Event Producer
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-INGEST.CMP-PRODUCER`
**Description:** Validates payloads against registered schemas and produces raw events to Kafka.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST.CMP-PRODUCER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-INGEST.CMP-PRODUCER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER] Implement Kafka Brokers
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER`
**Description:** Broker cluster storing and serving event streams.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-BROKER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY] Implement Schema Registry
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY`
**Description:** Central registry for event schemas with compatibility checks.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-KAFKA.CMP-REGISTRY` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER] Implement Jupyter Workspace
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER`
**Description:** JupyterLab server with Spark Connect sessions and Iceberg catalogs mounted.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-NOTEBOOKS.CMP-JUPYTER` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH] Implement Lambda Batch Layer
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH`
**Description:** Scheduled Spark batch jobs reading Bronze tables and building Silver/Gold layers; the lambda architecture authoritative view.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA] Implement Kappa Pipeline
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA`
**Description:** Streaming-only pipeline serving all views from the event log, for comparison with lambda.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM] Implement Lambda Speed Layer
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM`
**Description:** Spark Structured Streaming jobs consuming Kafka and continuously merging into Iceberg tables.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS] Implement Ossie Semantic Models
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS`
**Description:** Declarative Ossie YAML datasets, metrics, dimensions and relationships bound to governed tables.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-MODELS` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR] Implement Ossie Spec Validator
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR`
**Description:** CI job validating Ossie YAML against the Ossie spec and checking bound tables exist.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI] Implement Curated Data API
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI`
**Description:** Resolves governed tables through the catalog and serves queries over REST.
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
**Description:** Livy REST server for submitting and monitoring Spark jobs over HTTPS.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-LIVY`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-LIVY` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME] Implement Spark Runtime
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME`
**Description:** Spark cluster runtime executing submitted workloads.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ] Implement Governance and ACLs
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ`
**Description:** Catalog-level identity, privileges, and audit for all table access.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ` to the implementation.
- [ ] Add a test referencing the ID.

## [SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI] Implement Iceberg REST Catalog API
**Type:** Story
**Status:** planned
**Traceability:** `SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI`
**Description:** Serves the Iceberg REST Catalog spec: namespace/table lifecycle, loads, commits, credential vending.
**Required annotation:** `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-id: SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI` to the implementation.
- [ ] Add a test referencing the ID.

## [REL-AGENT-SEMANTIC-01] Implement Fetch AI-ready semantic context
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-AGENT-SEMANTIC-01`
**Required annotation:** `@arch-rel: REL-AGENT-SEMANTIC-01`
**Required test name:** `Test_REL_AGENT_SEMANTIC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-AGENT-SEMANTIC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_AGENT_SEMANTIC_01_Behaviour`.

## [REL-ANALYST-SERVING-01] Implement Consume curated data products
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ANALYST-SERVING-01`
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
**Required annotation:** `@arch-rel: REL-BI-SEMANTIC-01`
**Required test name:** `Test_REL_BI_SEMANTIC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-BI-SEMANTIC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_BI_SEMANTIC_01_Behaviour`.

## [REL-BI-UC-01] Implement Query governed tables
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-BI-UC-01`
**Required annotation:** `@arch-rel: REL-BI-UC-01`
**Required test name:** `Test_REL_BI_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-BI-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_BI_UC_01_Behaviour`.

## [REL-DEV-EVENTAPPS-01] Implement Build and deploy event-driven services
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-DEV-EVENTAPPS-01`
**Required annotation:** `@arch-rel: REL-DEV-EVENTAPPS-01`
**Required test name:** `Test_REL_DEV_EVENTAPPS_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-DEV-EVENTAPPS-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_DEV_EVENTAPPS_01_Behaviour`.

## [REL-ENG-SPARK-01] Implement Submit batch Spark jobs
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ENG-SPARK-01`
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
**Required annotation:** `@arch-rel: REL-ENG-SPARK-02`
**Required test name:** `Test_REL_ENG_SPARK_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ENG-SPARK-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ENG_SPARK_02_Behaviour`.

## [REL-EVENTAPPS-KAFKA-01] Implement Consume events and publish processed results
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-EVENTAPPS-KAFKA-01`
**Required annotation:** `@arch-rel: REL-EVENTAPPS-KAFKA-01`
**Required test name:** `Test_REL_EVENTAPPS_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-EVENTAPPS-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_EVENTAPPS_KAFKA_01_Behaviour`.

## [REL-INGEST-KAFKA-01] Implement Publish raw events
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-KAFKA-01`
**Required annotation:** `@arch-rel: REL-INGEST-KAFKA-01`
**Required test name:** `Test_REL_INGEST_KAFKA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-KAFKA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_KAFKA_01_Behaviour`.

## [REL-NOTEBOOKS-SPARK-01] Implement Execute Spark sessions from notebooks
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-NOTEBOOKS-SPARK-01`
**Required annotation:** `@arch-rel: REL-NOTEBOOKS-SPARK-01`
**Required test name:** `Test_REL_NOTEBOOKS_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-NOTEBOOKS-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_NOTEBOOKS_SPARK_01_Behaviour`.

## [REL-PIPELINES-KAFKA-01] Implement Consume event streams
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-KAFKA-01`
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
**Required annotation:** `@arch-rel: REL-PIPELINES-KAFKA-02`
**Required test name:** `Test_REL_PIPELINES_KAFKA_02_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-KAFKA-02` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_KAFKA_02_Behaviour`.

## [REL-PIPELINES-LAKEHOUSE-01] Implement Write Bronze and Silver data files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-LAKEHOUSE-01`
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
**Required annotation:** `@arch-rel: REL-PIPELINES-LAKEHOUSE-03`
**Required test name:** `Test_REL_PIPELINES_LAKEHOUSE_03_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-LAKEHOUSE-03` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_LAKEHOUSE_03_Behaviour`.

## [REL-PIPELINES-UC-01] Implement Commit streaming micro-batches
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-PIPELINES-UC-01`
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
**Required annotation:** `@arch-rel: REL-PIPELINES-UC-03`
**Required test name:** `Test_REL_PIPELINES_UC_03_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-PIPELINES-UC-03` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_PIPELINES_UC_03_Behaviour`.

## [REL-SEMANTIC-UC-01] Implement Bind metrics to governed tables
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SEMANTIC-UC-01`
**Required annotation:** `@arch-rel: REL-SEMANTIC-UC-01`
**Required test name:** `Test_REL_SEMANTIC_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SEMANTIC-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SEMANTIC_UC_01_Behaviour`.

## [REL-SERVING-LAKEHOUSE-01] Implement Read table files with vended credentials
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SERVING-LAKEHOUSE-01`
**Required annotation:** `@arch-rel: REL-SERVING-LAKEHOUSE-01`
**Required test name:** `Test_REL_SERVING_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SERVING-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SERVING_LAKEHOUSE_01_Behaviour`.

## [REL-SERVING-UC-01] Implement Resolve and query governed tables
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SERVING-UC-01`
**Required annotation:** `@arch-rel: REL-SERVING-UC-01`
**Required test name:** `Test_REL_SERVING_UC_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SERVING-UC-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SERVING_UC_01_Behaviour`.

## [REL-UC-LAKEHOUSE-01] Implement Manage metadata and vend storage credentials
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-UC-LAKEHOUSE-01`
**Required annotation:** `@arch-rel: REL-UC-LAKEHOUSE-01`
**Required test name:** `Test_REL_UC_LAKEHOUSE_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-UC-LAKEHOUSE-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_UC_LAKEHOUSE_01_Behaviour`.

## [REL-UPSTREAM-INGEST-01] Implement Send domain events and files
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-UPSTREAM-INGEST-01`
**Required annotation:** `@arch-rel: REL-UPSTREAM-INGEST-01`
**Required test name:** `Test_REL_UPSTREAM_INGEST_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-UPSTREAM-INGEST-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_UPSTREAM_INGEST_01_Behaviour`.

