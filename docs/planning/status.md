# Planning status — reconciled 2026-12-19

This page is the hand-maintained status layer over the generated
[`tickets.md`](tickets.md), with detailed delivery planning tracked in
[`plan.md`](plan.md), [`tasks.md`](tasks.md) and [`progress.md`](progress.md),
and governed-intent/evidence/execution artifacts in
`platform.ewp.yaml`, `platform.evidence.yaml` and `platform.execution.yaml`.
The generated ticket file is not edited by hand.

## Why the open tickets are all "planned"

D4 emits a ticket for every non-deprecated container, component or relationship
whose `plan_refs` is empty. The ticket status is the sidecar status:

- `planned` = still open work;
- `active` + `plan_refs` = implemented and linked to evidence, so no ticket;
- `deprecated` = retired, no ticket.

So an all-`planned` ticket file is not evidence that nothing has been done. It
means every item still in the file is genuinely open. This reconciliation
closed the stale items and left **0 open tickets**; the OpenLineage/Marquez and
Supabase increment adds active entities with `plan_refs` and keeps the backlog
at **0 open tickets**. CI now runs the linter with `--strict-tickets`, so an
active entity with no `plan_refs` fails the gate.

## Reconciled in this pass

Activated and linked to evidence:

| Relationship | Evidence |
| :--- | :--- |
| `REL-AGENT-SEMANTIC-01` | `src/alembic_platform/agents/tools.py` calls the semantic API; `docs/evidence/apps-verification.md` |
| `REL-INGEST-KAFKA-02` | `src/alembic_platform/streaming/ingest/seed_loader.py --mode stream`; `docs/evidence/workload-verification.md` |
| `REL-SEMANTIC-UC-02` | `src/alembic_platform/semantics/validate.py` checks every bound table |
| `REL-DEV-SEMANTIC-01` | `src/alembic_platform/semantics/models/*.ossie.yaml`; workload verification |
| `REL-ENG-CHAOS-01` | `scripts/operations/drill.sh`; workload verification |
| `REL-UC-IDP-01` | Dex → UC token exchange; `compose/verify/governance/verify-idp.sh` |
| `REL-UC-UC-01` | UC authorization enabled; anonymous 401; grants enforced |
| `REL-AGENTS-IDP-01` | `svc-agents` read-only UC identity; agent tools pass |

Retired because the model pointed at the wrong component:

| Relationship | Why |
| :--- | :--- |
| `REL-INGEST-UC-01` | The seed loader writes staging parquet only; Bronze is loaded and committed by the Spark batch pipeline (`REL-PIPELINES-UC-02`). |
| `REL-INGEST-LAKEHOUSE-01` | Same: Bronze files are written by the batch pipeline (`REL-PIPELINES-LAKEHOUSE-02`), not the loader. |

Earlier reconciliations corrected the loader description and removed a
premature Dagster ontology annotation; both capabilities are now implemented
(real TLC download/Bronze replay and the Dagster ontology rebuild job).

## Remaining work — 0 tickets

The authorization migration is complete: UC enforces privileges, service
tokens are exchanged through Dex, and Spark/PyIceberg/Trino/Flink/Kyuubi/agents
all use per-service token files. See
[`../spikes/governance.md`](../evidence/governance.md).

Telemetry instrumentation is complete: all 19 `REL-*-TELEMETRY-01`
relationships are active. Python services and pipeline jobs emit OTLP through
`src/alembic_platform/core/telemetry.py`; infrastructure containers are covered by
`src/alembic_platform/observability/telemetry_agent.py` (Docker logs, container gauges, availability probe
spans). See [`../spikes/governance.md`](../evidence/governance.md) under
telemetry.

Agent capabilities are also complete: the tools ground in the documentation
MCP, run strictly read-only Spark SQL as `svc-agents` with row/time limits and
audit, and evaluate the Kafka findings stream against recorded incidents using
UC telemetry evidence. D4 v1.7 execution governance and continuous assurance
are adopted with a clean runtime/drift pilot. See
[`../spikes/governance.md`](../evidence/governance.md).

Orchestration and the control plane are complete: Dagster runs
`ontology_rebuild_job` (also in `daily_platform`) and the platform-owned
`zava_bronze_ingestion` job (PostgreSQL source → `platform.zava_bronze.*`
Iceberg with JWT/OIDC KeyVault broker secret resolution), followed by
`zava_silver_transformation`/`zava_gold_transformation` jobs (Silver cleansing
+ DQ and Gold dimensional/metrics models, triggerable from the control-plane
Transformations dialog); `scripts/operations/drill.sh` drill 8 and the
chaos API verify Dagster scheduler recovery; and the Portal control plane
exposes Dex/RBAC-gated job launches, chaos drills and service actions. See
[`../spikes/control-plane.md`](../evidence/control-plane.md).

Data ingestion is complete: the loader downloads pinned real TLC parquet
(green/yellow May 2024) with retry/backoff and SHA-256 verification,
normalizes the real batch/stream paths to the trip-event contract, and replays
selected Bronze pickup windows onto Kafka through PyIceberg/UC REST + S3. See
[`../spikes/tlc-ingestion.md`](../evidence/tlc-ingestion.md).

The final smaller gaps are complete: Grafana provisions and fires the alert
bridge probe rule end to end; the Git-reviewed ontology curation manifest is
merged with endpoint validation; Kyuubi's experimental `FLINK_SQL` engine is
fronted using a shared Flink 1.19.2 distribution while the kappa cluster stays
1.20.5; and the semantic API executes metric SQL through the catalog-configured
Spark 4.1 Thrift Server (`engine=spark-thrift`). See
[`../spikes/smaller-gaps.md`](../evidence/smaller-gaps.md).

## Multi-product control plane (separate repository)

The multi-product asset/deployment control plane is a separate project
(`../data-platform-control-plane`, `SYS-CONTROL-PLANE`). Requirements that
live in this platform repository — OIDC security-group claims and product
service principals, OTLP ingestion, Unity Catalog/Iceberg database adapter and
product trust observations — are recorded in
[`../spikes/control-plane-integration.md`](../evidence/control-plane-integration.md)
and `DEC-DP-029`. The planned flows are modelled as `EXT-CONTROL-PLANE` with
`REL-CONTROL-PLANE-IDP-01` and `REL-CONTROL-PLANE-UC-01`; OTLP ingestion is
recorded there and modelled as `REL-API-DATAPLATFORM-01` from the control-plane
side. The local reference platform integration is now implemented and verified:
Dex exposes local reference users with `groups` claims, a public
`control-plane` PKCE client and per-product service-principal clients with
client-credentials group claims; `compose/init/governance/provision-uc-authz.sh` provisions product UC
identities/grants; `compose/verify/governance/verify-idp.sh` passes 9/9; and the control-plane v0.4.0
base working lifecycle (project -> workspace -> service principals -> linked
governed assets -> trust observations -> deterministic plan -> Flowable
approval/apply as product principal -> UC table/properties/grant verification
-> rollback table/namespace removal -> project teardown, plus browser PKCE login)
passed live (`docs/evidence/control-plane-integration.md` §8,
`EVD-DP-CPINT-01`). Remaining follow-ups are OTLP collector dashboards and
OpenBao production hardening (`DP-T-006`), automated read-only trust/lineage
observation feed plus finer per-schema UC scoping (`DP-T-007`), production
workstation IdP federation, and data-platform D4 v2.9.0 adoption (`DP-T-008`).
See [`../spikes/control-plane-integration.md`](../evidence/control-plane-integration.md)
and `docs/planning/tasks.md`.

## OpenLineage, Supabase and D4 v2.3.1

The latest increment adds OpenLineage/Marquez lineage and a self-hosted
Supabase application backend (`docs/evidence/lineage-supabase.md`), a user-facing
BaaS web application (`docs/evidence/supabase-frontend.md`, `CNT-WEBAPP`), and
adopts D4 v2.3.1 risk-based governance, scoped warning budgets, visual/print
polish and tabbed multi-format architecture diagrams (`d4.policy.yaml`,
`d4 conformance`, `d4.views.yaml`, `docs/evidence/governance-policy.md`,
`docs/evidence/d4-v2.1-style.md`,
`docs/evidence/d4-v2.1.1-actor-glyphs.md`,
`docs/evidence/d4-v2.2-scoped-budgets.md`,
`docs/evidence/d4-v2.3-visual-print-polish.md`,
`docs/evidence/d4-v2.3.1-tabbed-diagrams.md`). `SYS-DATA-PLATFORM` is assigned
to the `high` tier and is conformant with **0 errors and 36 warnings** under
the 40-warning total budget, independently bounded by `D4-G054 <= 33`,
`D4-G077 <= 3`, `scan <= 33` and `contracts <= 3`. The project theme uses the
v2.3 `#E2E8F0` external fill and a cross-boundary width of `2` for print;
`themes/classic.yaml` is vendored as an optional pre-v2.1 alternative. Every
architecture page shows six tabs (Draw.io SVG, PlantUML render, Structurizr
render, Mermaid, PlantUML source, Structurizr DSL), with all four L2 filtered
views now compiled to PlantUML and Structurizr as well. The v2.1.1
actor-glyph visual review confirmed natural proportions and reported
label/port collision findings upstream; the docs CI import issue is fixed
(`pytest.ini` pythonpath and six catalog sources). New active entities carry
annotations and evidence; the generated ticket backlog remains **0 open
tickets**.


## Phase E — External project repositories and Deployment API (delivered)

Delivered under `EWP-DP-PHASEE-01` / `DEC-DP-032`:
`SYS-DATA-PLATFORM.CNT-SOURCECONTROL` (Forgejo 12.0.0),
`CNT-CICD` (Woodpecker 3.21.0 server + Docker agent, loopback-only `gitci`
profile) and `CNT-DEPLOYMENT` (platform Deployment API hosting the shared
planner/policy/adapter engine) are active. Contracts:
`contracts/delivery/deployment-api.openapi.yaml`,
`contracts/delivery/deployment-environment.schema.json`; configuration:
`config/deployment/deployment.yaml`. Live evidence: `EVD-DP-PHASEE-01` to `-03`.

## Recommended order

All tracked tickets are closed. Future work starts by adding new sidecar
elements or relationships with `plan_refs`; planned capabilities remain honest
where an upstream limitation is tracked (the Kyuubi Flink front is experimental
and documented in `docs/evidence/smaller-gaps.md`). Follow-ups documented for the
new tier include Ontology lineage import, Spark 3.5/Flink OpenLineage
coverage, and backup/restore chaos drills for the Marquez and Supabase
databases.

Regenerate the ticket file after sidecar changes:

```bash
python3 scripts/d4/compile-all.py --arch system.arch.yaml --config d4.config.yaml
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
python3 d4_linter.py --arch system.arch.yaml --config d4.config.yaml --strict-tickets
```

## KeyVault broker capability

`SYS-DATA-PLATFORM.CNT-KEYVAULT` adds a provider-neutral secret broker sidecar
(FastAPI `POST /v1/secrets/resolve`, OIDC-authenticated, prefix-scoped) with
**OpenBao 2.7.4** as the first KV v2 backend behind a swappable provider
adapter (`DEC-DP-030`, `docs/evidence/keyvault-broker.md`). OpenBao is internal
to the compose network; applications and the external control plane resolve
`secret://` references only through the broker API. The local reference uses
OpenBao dev mode; production raft/auto-unseal/AppRole/TLS and rotation are
explicit follow-ups.

## Portainer container management UI

`SYS-DATA-PLATFORM.CNT-PORTAINER` adds Portainer CE 2.45.6 as a loopback-only
container management console in the `apps` profile
(`docs/evidence/portainer.md`, `DP-T-010`). It mounts the Docker socket and the
bind-mounted `data/portainer/` state directory and publishes HTTP
`127.0.0.1:9002` and HTTPS `127.0.0.1:9443`. The reference admin credential is
**admin** with the 12-character reference password from the git-ignored
`.env` (bcrypt hash passed to
`--admin-password` on first initialization); change it before using the
console beyond the laptop. D4 models it as `CNT-PORTAINER.CMP-CONSOLE` with
`REL-ENG-PORTAINER-01`; the stack has no dependency on it.

## D4 v2.11.0, Alembic naming and anatomy theme

The platform is now **Alembic** in display names only; `SYS-DATA-PLATFORM`,
`EXT-CONTROL-PLANE` and every other traceability ID, the repository name and
the compose/container/network identifiers are unchanged. The vendored D4
tooling is **v2.11.0** (was v2.3.1) and the project theme is
`themes/anatomy.yaml`, the v2.11 anatomy candidate with `node_width: 340`.
Generated pages use the v2.11 page template with the `d4-docs.css` recipe; the
tabbed multi-format diagram pages are unchanged. The linter reports 0 errors
and 74 warnings (51 `D4-L057` density, 15 `D4-L031` boundary audit, 7 `D4-L058`
vertical fit on the Supabase container, 1 `D4-L046`). The running `docs` and
`docs-mcp` containers still serve the previous build until they are rebuilt.


## Project repositories, Git/CI testbed and Deployment API (planned)

The boundary is recorded in `DEC-DP-031` and
`docs/evidence/project-git-deployment.md`: data-platform projects live in their
own repositories with their own deployment systems and are never added to the
core `data-platform` / `data-platform-control-plane` repos. The control plane
designs, governs and commits proposals to project repos (and promotes versions
in the UI for projects without Git); it does not execute project deployment.
The platform owns the environment-aware Deployment API (`CNT-DEPLOYMENT`) that
project pipelines and UI promotion call for `develop`/`uat`/`production`.

The local testbed will use existing OSS rather than a bespoke product:
**Forgejo** for Git hosting (`CNT-SOURCECONTROL`) and **Woodpecker CI**
server + Docker runner for pipelines (`CNT-CICD`). D4 now models them as
`planned` with an `L3-deployment` view; nothing is implemented yet. Work is
tracked as `DP-T-011` (Git/CI testbed), `DP-T-012` (Deployment API),
`DP-T-013` (control-plane Git client/promotion, handoff) and `DP-T-014`
(dual-workflow verification).

## Domain-aligned repository and docs reorganization (delivered, DP-T-015)

- **Decision:** `DEC-DP-033`; EWP/execution `EWP-DP-REORG-01` / `RUN-DP-REORG-01`.
- **Code layout:** application code under `src/alembic_platform/<domain>/`, tests under `tests/<domain>/`, domain configs/contracts/IaC/scripts grouped by domain/function (`apps/` removed with clean cutover).
- **Docs layout:** `docs/start/`, `docs/domains/`, `docs/connecting/`, `docs/reference/`, `docs/evidence/`; generated D4 architecture paths kept stable at `docs/architecture/`.
- **Control plane:** D4 architecture, decisions, threat model, runbooks and standards published from the sibling repository into `docs/domains/delivery/control-plane/` via `scripts/docs/sync-control-plane-docs.py` (provenance manifest + `--check`).
- **Verification:** host tests 59 passed/133 skipped; docs/MCP live verification 32 passed/0 failed; docs build `svg_blocks=30 format_tabs=6`; sync check OK; compose config valid; D4 gates green.
