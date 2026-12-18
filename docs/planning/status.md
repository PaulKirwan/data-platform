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
closed the stale items and left 4 open tickets after the real TLC ingestion and
Bronze replay batch. CI now runs the linter with `--strict-tickets`, so an
active entity with no `plan_refs` fails the gate.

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

## Remaining work — 4 tickets

The authorization migration is complete: UC enforces privileges, service
tokens are exchanged through Dex, and Spark/PyIceberg/Trino/Flink/Kyuubi/agents
all use per-service token files. See
[`../spikes/governance.md`](../spikes/governance.md).

Telemetry instrumentation is complete: all 19 `REL-*-TELEMETRY-01`
relationships are active. Python services and pipeline jobs emit OTLP through
`apps/telemetry.py`; infrastructure containers are covered by
`apps/telemetry_agent.py` (Docker logs, container gauges, availability probe
spans). See [`../spikes/governance.md`](../spikes/governance.md) under
telemetry.

Agent capabilities are also complete: the tools ground in the documentation
MCP, run strictly read-only Spark SQL as `svc-agents` with row/time limits and
audit, and evaluate the Kafka findings stream against recorded incidents using
UC telemetry evidence. D4 v1.7 execution governance and continuous assurance
are adopted with a clean runtime/drift pilot. See
[`../spikes/governance.md`](../spikes/governance.md).

Orchestration and the control plane are complete: Dagster now runs
`ontology_rebuild_job` (also in `daily_platform`) through an authenticated
`POST /rebuild` call to the ontology API; `chaos/drill.sh` drill 8 and the
chaos API verify Dagster scheduler recovery; and the Portal control plane
exposes Dex/RBAC-gated job launches, chaos drills and service actions. See
[`../spikes/control-plane.md`](../spikes/control-plane.md).

Data ingestion is complete: the loader downloads pinned real TLC parquet
(green/yellow May 2024) with retry/backoff and SHA-256 verification,
normalizes the real batch/stream paths to the trip-event contract, and replays
selected Bronze pickup windows onto Kafka through PyIceberg/UC REST + S3. See
[`../spikes/tlc-ingestion.md`](../spikes/tlc-ingestion.md).

### 1. Smaller gaps — 4 tickets

`REL-GRAFANA-GRAFANA-01` (provision the Grafana alert rule that fires the
verified bridge), `REL-ENG-ONTOLOGY-01` (manual ontology curation surface),
`REL-KYUUBI-FLINK-01` (experimental Flink SQL gateway), and
`REL-SEMANTIC-SPARK-01` (Spark Thrift alternative execution path).

## Recommended order

1. Smaller gaps (Grafana alert rule, ontology curation, Flink SQL gateway,
   Spark Thrift semantic path).

Regenerate the ticket file after sidecar changes:

```bash
python3 scripts/compile-all.py --arch system.arch.yaml --config d4.config.yaml
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
python3 d4_linter.py --arch system.arch.yaml --config d4.config.yaml --strict-tickets
```
