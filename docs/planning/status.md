# Planning status — reconciled 2026-12-13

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
closed the stale items and left 37 open tickets. CI now runs the linter with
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

Retired because the model pointed at the wrong component:

| Relationship | Why |
| :--- | :--- |
| `REL-INGEST-UC-01` | The seed loader writes staging parquet only; Bronze is loaded and committed by the Spark batch pipeline (`REL-PIPELINES-UC-02`). |
| `REL-INGEST-LAKEHOUSE-01` | Same: Bronze files are written by the batch pipeline (`REL-PIPELINES-LAKEHOUSE-02`), not the loader. |

Also corrected the loader description: it generates a synthetic TLC-shaped
batch/feed; real TLC download and replay-from-Bronze are still planned. Removed
the premature Dagster ontology annotation; that edge has no job yet.

## Remaining work — 37 tickets

### 1. Authorization migration — 3 tickets

`REL-UC-IDP-01`, `REL-UC-UC-01`, `REL-AGENTS-IDP-01`.

This is the critical path and is gated deliberately. Dex and the UC OIDC
properties are ready; every Spark, PyIceberg, Trino, Flink, Kyuubi and agent
client must move to token exchange before `UC_AUTHORIZATION=enable`. Checklist:
[`../spikes/governance.md`](../spikes/governance.md).

### 2. Telemetry instrumentation — 19 tickets

`REL-{AGENTS,CHAOS,EVENTAPPS,FLINK,GRAFANA,IDP,INGEST,KAFKA,KYUUBI,LAKEHOUSE,METRICS,NOTEBOOKS,ONTOLOGY,ORCH,PIPELINES,SEMANTIC,SERVING,SPARK,UC}-TELEMETRY-01`.

This is one workstream, not 19 projects: instrument each producer with the
OTLP SDK, point it at the collector, and add a per-component telemetry test.
The collector and Iceberg landing tables already exist; the producers do not
emit yet.

### 3. Agent capabilities — 4 tickets

`REL-AGENTS-DOCS-01`, `REL-AGENTS-KAFKA-02`, `REL-AGENTS-SPARK-01`,
`REL-AGENTS-UC-01`.

Current agent tools cover catalog, semantic, ontology and serving metadata.
Still missing: docs-MCP grounding, consuming the findings stream, read-only
Spark SQL with limits/audit, and evaluation against recorded incidents.

### 4. Orchestration and control plane — 5 tickets

`CNT-PORTAL.CMP-CONTROL`, `REL-CHAOS-ORCH-01`, `REL-ORCH-ONTOLOGY-01`,
`REL-PORTAL-CHAOS-01`, `REL-PORTAL-ORCH-01`.

Dagster runs export, reconcile and maintenance on a schedule. Still missing:
ontology rebuild job, chaos drill for the scheduler, and portal actions to
trigger jobs/drills behind IdP/RBAC.

### 5. Data/ingest gaps — 2 tickets

`REL-TLC-INGEST-01`, `REL-INGEST-LAKEHOUSE-03`.

The reference uses a synthetic TLC stand-in. Real TLC download and
replay-from-Bronze onto Kafka are not implemented.

### 6. Smaller gaps — 4 tickets

`REL-GRAFANA-GRAFANA-01` (provision the Grafana alert rule that fires the
verified bridge), `REL-ENG-ONTOLOGY-01` (manual ontology curation surface),
`REL-KYUUBI-FLINK-01` (experimental Flink SQL gateway), and
`REL-SEMANTIC-SPARK-01` (Spark Thrift alternative execution path).

## Recommended order

1. Authorization migration (unblocks agent identity and the control plane).
2. Telemetry sweep (largest backlog reduction; one shared implementation).
3. Agent capabilities, starting with read-only Spark SQL and docs grounding.
4. Orchestration/control-plane completion.
5. Data/ingest and smaller gaps.

Regenerate the ticket file after sidecar changes:

```bash
python3 scripts/compile-all.py --arch system.arch.yaml --config d4.config.yaml
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
python3 d4_linter.py --arch system.arch.yaml --config d4.config.yaml --strict-tickets
```
