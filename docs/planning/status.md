# Planning status — reconciled 2026-12-15

This page is the hand-maintained status layer over the generated
[`tickets.md`](tickets.md). The generated file is not edited by hand.

## Why the open tickets are all "planned"

D4 emits a ticket for every non-deprecated container, component or relationship
whose `plan_refs` is empty. The ticket status is the sidecar status:

- `planned` = still open work;
- `active` + `plan_refs` = implemented and linked to evidence, so no ticket;
- `deprecated` = retired, no ticket.

So an all-`planned` ticket file is not evidence that nothing has been done. It
means every item still in the file is genuinely open. This reconciliation
closed the stale items and left 30 open tickets. CI now runs the linter with
`--strict-tickets`, so an active entity with no `plan_refs` fails the gate.

## Reconciled in this pass

Activated and linked to evidence:

| Relationship | Evidence |
| :--- | :--- |
| `REL-AGENT-SEMANTIC-01` | `apps/agents/tools.py` calls the semantic API; `docs/spikes/apps-verification.md` |
| `REL-INGEST-KAFKA-02` | `apps/ingest/seed_loader.py --mode stream`; `docs/spikes/workload-verification.md` |
| `REL-SEMANTIC-UC-02` | `apps/semantic/validate.py` checks every bound table |
| `REL-DEV-SEMANTIC-01` | `apps/semantic/models/*.ossie.yaml`; workload verification |
| `REL-ENG-CHAOS-01` | `chaos/drill.sh`; workload verification |
| `REL-UC-IDP-01` | Dex → UC token exchange; `compose/verify-idp.sh` |
| `REL-UC-UC-01` | UC authorization enabled; anonymous 401; grants enforced |
| `REL-AGENTS-IDP-01` | `svc-agents` read-only UC identity; agent tools pass |

Retired because the model pointed at the wrong component:

| Relationship | Why |
| :--- | :--- |
| `REL-INGEST-UC-01` | The seed loader writes staging parquet only; Bronze is loaded and committed by the Spark batch pipeline (`REL-PIPELINES-UC-02`). |
| `REL-INGEST-LAKEHOUSE-01` | Same: Bronze files are written by the batch pipeline (`REL-PIPELINES-LAKEHOUSE-02`), not the loader. |

Also corrected the loader description: it generates a synthetic TLC-shaped
batch/feed; real TLC download and replay-from-Bronze are still planned. Removed
the premature Dagster ontology annotation; that edge has no job yet.

## Remaining work — 30 tickets

The authorization migration is complete: UC enforces privileges, service
tokens are exchanged through Dex, and Spark/PyIceberg/Trino/Flink/Kyuubi/agents
all use per-service token files. See
[`../spikes/governance.md`](../spikes/governance.md).

### 1. Telemetry instrumentation — 15 tickets

`REL-{CHAOS,EVENTAPPS,FLINK,GRAFANA,IDP,INGEST,KAFKA,KYUUBI,LAKEHOUSE,METRICS,NOTEBOOKS,ORCH,PIPELINES,SPARK,UC}-TELEMETRY-01`.

The first batch is implemented: `apps/telemetry.py` emits OTLP logs, metrics,
traces and audit records; the collector has log/audit/metric/trace pipelines;
serving, semantic, ontology, portal and the agents are instrumented and
verified. See [`../spikes/governance.md`](../spikes/governance.md) under
"Telemetry instrumentation (first batch)".

The remaining 15 producers need separate receivers or SDK hookups (Kafka,
Spark, Flink, Kyuubi, Lakehouse, Grafana, IDP, UC, Metrics, Chaos, notebooks
plus the ingest/event/orchestration/pipeline jobs), each with a per-component
telemetry test.

### 2. Agent capabilities — 4 tickets

`REL-AGENTS-DOCS-01`, `REL-AGENTS-KAFKA-02`, `REL-AGENTS-SPARK-01`,
`REL-AGENTS-UC-01`.

Current agent tools cover catalog, semantic, ontology and serving metadata.
Still missing: docs-MCP grounding, consuming the findings stream, read-only
Spark SQL with limits/audit, and evaluation against recorded incidents.

### 3. Orchestration and control plane — 5 tickets

`CNT-PORTAL.CMP-CONTROL`, `REL-CHAOS-ORCH-01`, `REL-ORCH-ONTOLOGY-01`,
`REL-PORTAL-CHAOS-01`, `REL-PORTAL-ORCH-01`.

Dagster runs export, reconcile and maintenance on a schedule. Still missing:
ontology rebuild job, chaos drill for the scheduler, and portal actions to
trigger jobs/drills behind IdP/RBAC.

### 4. Data/ingest gaps — 2 tickets

`REL-TLC-INGEST-01`, `REL-INGEST-LAKEHOUSE-03`.

The reference uses a synthetic TLC stand-in. Real TLC download and
replay-from-Bronze onto Kafka are not implemented.

### 5. Smaller gaps — 4 tickets

`REL-GRAFANA-GRAFANA-01` (provision the Grafana alert rule that fires the
verified bridge), `REL-ENG-ONTOLOGY-01` (manual ontology curation surface),
`REL-KYUUBI-FLINK-01` (experimental Flink SQL gateway), and
`REL-SEMANTIC-SPARK-01` (Spark Thrift alternative execution path).

## Recommended order

1. Telemetry sweep (largest backlog reduction; one shared implementation).
2. Agent capabilities, starting with read-only Spark SQL and docs grounding.
3. Orchestration/control-plane completion.
4. Data/ingest and smaller gaps.

Regenerate the ticket file after sidecar changes:

```bash
python3 scripts/compile-all.py --arch system.arch.yaml --config d4.config.yaml
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
python3 d4_linter.py --arch system.arch.yaml --config d4.config.yaml --strict-tickets
```
