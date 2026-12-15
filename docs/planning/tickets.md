# D4 Work Breakdown

## D4-T-D1D9491A — [REL-ENG-ONTOLOGY-01] Implement Curate ontology relations (planned manual surface)
**Ticket ID:** `D4-T-D1D9491A`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-ENG-ONTOLOGY-01`
**Description:** The current ontology builder derives catalog and semantic relations automatically; a manual Git-based curation surface is not implemented.
**Required annotation:** `@arch-rel: REL-ENG-ONTOLOGY-01`
**Required test name:** `Test_REL_ENG_ONTOLOGY_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-ENG-ONTOLOGY-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_ENG_ONTOLOGY_01_Behaviour`.
- [ ] Replace `D4-T-D1D9491A` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-4C1E5962 — [REL-GRAFANA-GRAFANA-01] Implement Fire alert webhooks at the bridge (planned rule)
**Ticket ID:** `D4-T-4C1E5962`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-GRAFANA-GRAFANA-01`
**Description:** Planned Grafana alerting rule. The bridge and webhook path are verified by direct post, but Grafana does not yet fire the rule.
**Required annotation:** `@arch-rel: REL-GRAFANA-GRAFANA-01`
**Required test name:** `Test_REL_GRAFANA_GRAFANA_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-GRAFANA-GRAFANA-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_GRAFANA_GRAFANA_01_Behaviour`.
- [ ] Replace `D4-T-4C1E5962` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-B2D53F06 — [REL-INGEST-LAKEHOUSE-03] Implement Read Bronze to rebuild event windows (planned)
**Ticket ID:** `D4-T-B2D53F06`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-INGEST-LAKEHOUSE-03`
**Description:** Planned hybrid replay path (DEC-DP-010): Bronze is the durable log; the loader would re-stream a selected window onto Kafka. The current seed loader generates synthetic trips and does not read Bronze.
**Required annotation:** `@arch-rel: REL-INGEST-LAKEHOUSE-03`
**Required test name:** `Test_REL_INGEST_LAKEHOUSE_03_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-INGEST-LAKEHOUSE-03` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_INGEST_LAKEHOUSE_03_Behaviour`.
- [ ] Replace `D4-T-B2D53F06` with the tracker ticket ID in `plan_refs` when filed.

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

## D4-T-BF542EC1 — [REL-SEMANTIC-SPARK-01] Implement Execute metric expressions via Spark SQL (reference path)
**Ticket ID:** `D4-T-BF542EC1`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-SEMANTIC-SPARK-01`
**Description:** Alternative execution via the 4.1 Thrift Server for single-tenant reference deployments; the primary path is REL-SEMANTIC-KYUUBI-01.
**Required annotation:** `@arch-rel: REL-SEMANTIC-SPARK-01`
**Required test name:** `Test_REL_SEMANTIC_SPARK_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-SEMANTIC-SPARK-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_SEMANTIC_SPARK_01_Behaviour`.
- [ ] Replace `D4-T-BF542EC1` with the tracker ticket ID in `plan_refs` when filed.

## D4-T-ABA26BD9 — [REL-TLC-INGEST-01] Implement Provide public trip datasets (planned real download)
**Ticket ID:** `D4-T-ABA26BD9`
**Type:** Integration Task
**Status:** planned
**Traceability:** `REL-TLC-INGEST-01`
**Description:** Planned real TLC ingestion: batch parquet history and the replayed live-trip feed defined in DEC-DP-006. The current loader uses a synthetic TLC-shaped stand-in; no TLC download is implemented.
**Required annotation:** `@arch-rel: REL-TLC-INGEST-01`
**Required test name:** `Test_REL_TLC_INGEST_01_Behaviour`
**Acceptance criteria:**
- [ ] Implement the behaviour described above.
- [ ] Add `@arch-rel: REL-TLC-INGEST-01` to the implementation.
- [ ] Add a contract/integration test named `Test_REL_TLC_INGEST_01_Behaviour`.
- [ ] Replace `D4-T-ABA26BD9` with the tracker ticket ID in `plan_refs` when filed.

