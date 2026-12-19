# Open Standards Data Platform

A model implementation of a modern data platform built entirely on open
source projects and open standards — explored, documented with
[D4](https://github.com/PaulKirwan/d4-docs) (diagram-driven documentation as
code), and run locally on a laptop with Docker Compose.

**Architecture source of truth:** [`system.arch.yaml`](system.arch.yaml) —
edit the sidecar, recompile the views, run the linter. Never edit generated
artifacts.

## The platform in one paragraph

Apache Kafka streams trip events from a seeded NYC TLC open-data domain into
Apache Iceberg tables on S3-compatible storage, governed by OSS Unity Catalog
(PostgreSQL metastore) exposing the Iceberg REST Catalog API. Apache Spark is
reached three ways — Livy (REST jobs), Spark Connect (gRPC sessions) and a
Thrift Server (JDBC) — and runs the lambda (batch + speed) and kappa pipeline
patterns under study. The platform is self-observing: OpenTelemetry telemetry
rides its own event streaming into Iceberg observability tables, replayable
by its own compute and surfaced in Grafana. A semantic layer
(Apache Ossie) and an ontology layer connect an agentic layer to the data;
agents interrogate the platform and act as a prototype monitoring system.
A BI semantic layer (Cube Core) and Metabase dashboards provide a second,
SQL-based consumption path over the governed exports. OpenLineage (Marquez)
captures Spark dataset/job lineage, and a self-hosted Supabase backend
(PostgreSQL, PostgREST, GoTrue, Storage, Realtime, Edge Functions, Studio,
Supavisor and Envoy) provides application APIs with a mirrored catalog view;
a small BaaS web app consumes its Auth, PostgREST and Edge Functions APIs and
is linked from the Portal.
A Zensical documentation site publishes the user guide, connection recipes and
compiled architecture views, and exposes the same content to agents over a
read-only MCP server.
A chaos harness crashes components and disks to demonstrate recovery, and a
Dex/RBAC-gated Portal control plane triggers Dagster jobs, ontology rebuilds
and recovery drills.

## Key docs

| Doc | What it is |
| :--- | :--- |
| [`system.arch.yaml`](system.arch.yaml) | Architecture source of truth (D4 sidecar) |
| [`docs/index.md`](docs/index.md) | Documentation site landing page |
| [`docs/user/`](docs/user/index.md) | User guide: getting started, DBCode connections, products, agents |
| [`docs/user/analytics/cube-metabase.md`](docs/user/analytics/cube-metabase.md) | Cube semantic layer + Metabase BI guide |
| [`docs/architecture/index.md`](docs/architecture/index.md) | Generated architecture landing page |
| [`docs/architecture/`](docs/architecture/overview.md) | Compiled views: Mermaid, Draw.io, PlantUML, Structurizr, Markdown pages |
| [`docs/planning/plan.md`](docs/planning/plan.md) | Delivery plan, phases, verification gates and risks |
| [`docs/planning/tasks.md`](docs/planning/tasks.md) | Tracked task backlog with architecture traceability and acceptance criteria |
| [`docs/planning/progress.md`](docs/planning/progress.md) | Dated progress log (newest first) for every work session |
| [`docs/planning/status.md`](docs/planning/status.md) | Reconciled status and remaining workstreams |
| [`docs/planning/tickets.md`](docs/planning/tickets.md) | Compiled work breakdown (generated) |
| [`docs/decisions.md`](docs/decisions.md) | Architecture decision log (DEC-DP-001…030) |
| [`docs/telemetry-schema.md`](docs/telemetry-schema.md) | Telemetry topic/envelope contract (pre-build) |
| [`docs/versions.md`](docs/versions.md) | Version matrix and pre-build integration spike checklist |

## Working with the D4 tooling

D4 **2.3.1** is vendored in `tools/`, `schema/` and `scripts/`. Project roots,
`docs_dir`, the theme (`themes/default.yaml`, with `themes/classic.yaml`
vendored as an optional pre-v2.1 alternative) and named views live in
`d4.config.yaml` / `d4.views.yaml`; governance risk tiers, conformance budgets
and scoped warning budgets live in `d4.policy.yaml`.

```bash
# preflight: config, roots, annotations, themes and artifacts
python3 tools/d4_doctor.py --arch system.arch.yaml --config d4.config.yaml
# after changing system.arch.yaml: compile every declared target
python3 scripts/compile-all.py --arch system.arch.yaml --config d4.config.yaml --views d4.views.yaml
# export the static SVG diagrams used by the docs site (draw.io CLI)
bash scripts/export-architecture-svg.sh
# render the PlantUML and Structurizr SVG tabs (pinned Docker images)
bash scripts/render-puml-svgs.sh
bash scripts/render-structurizr-svgs.sh
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
# verify the Zensical nav covers every generated page
python3 scripts/check-docs-nav.py --arch system.arch.yaml --config d4.config.yaml --zensical zensical.toml
# build the docs site (strict links, pinned Zensical image)
bash scripts/build-docs.sh
# SVG diagram exports require draw.io desktop on PATH plus Docker for the
# pinned PlantUML 1.2024.8 and Structurizr 2026.09.19 render images
# build and verify the docs site + MCP server
bash compose/verify-docs.sh
# verify producer OTLP -> collector -> Kafka for logs, metrics, traces and audit
bash compose/verify-telemetry.sh
# verify Cube Core + Metabase end to end
bash compose/verify-cube-metabase.sh
# create the TLC reports/dashboard and verify the AI gateway connection
bash compose/setup-metabase-reports.sh
bash compose/start-llm-gateway.sh
bash compose/verify-metabase-ai.sh
# validate before declaring work done
python3 d4_linter.py --arch system.arch.yaml --config d4.config.yaml --views d4.views.yaml --strict-tickets
# validate governed-intent artifacts (contracts, EWP, evidence)
python3 tools/d4.py contracts validate --contracts d4.contracts.yaml --arch system.arch.yaml
python3 tools/d4.py contracts validate --contracts d4.contracts.yaml --arch system.arch.yaml --check-content
python3 tools/d4.py ewp validate --ewp docs/planning/registry.ewp.yaml --arch system.arch.yaml --contracts d4.contracts.yaml --evidence docs/planning/registry.evidence.yaml
python3 tools/d4.py evidence validate --evidence docs/planning/registry.evidence.yaml --arch system.arch.yaml --ewp docs/planning/registry.ewp.yaml --contracts d4.contracts.yaml
# annotation scan, execution governance and continuous assurance (D4 v1.7)
mkdir -p build/d4
python3 tools/d4.py scan --arch system.arch.yaml --src src --src apps --tests tests --iac iac --iac compose --report-out build/d4/scan.json --json
python3 tools/d4.py agents validate --agents d4.agents.yaml --strict
python3 tools/d4.py execute check --execution docs/planning/d4-v17.execution.yaml --agents d4.agents.yaml --ewp docs/planning/d4-v17.ewp.yaml --evidence docs/planning/d4-v17.evidence.yaml
python3 tools/d4.py ewp validate --ewp docs/planning/platform.ewp.yaml --arch system.arch.yaml --contracts d4.contracts.yaml --evidence docs/planning/platform.evidence.yaml --strict
python3 tools/d4.py evidence validate --evidence docs/planning/platform.evidence.yaml --arch system.arch.yaml --ewp docs/planning/platform.ewp.yaml --contracts d4.contracts.yaml --strict
python3 tools/d4.py execute validate --execution docs/planning/platform.execution.yaml --agents d4.agents.yaml --ewp docs/planning/platform.ewp.yaml --evidence docs/planning/platform.evidence.yaml --strict
python3 tools/d4.py execute check --execution docs/planning/platform.execution.yaml --agents d4.agents.yaml --ewp docs/planning/platform.ewp.yaml --evidence docs/planning/platform.evidence.yaml
python3 scripts/collect-runtime.py --arch system.arch.yaml --compose compose/docker-compose.yml --contracts d4.contracts.yaml --inventory compose --out build/d4/runtime.yaml
python3 tools/d4.py runtime validate --runtime build/d4/runtime.yaml --arch system.arch.yaml --contracts d4.contracts.yaml
python3 tools/d4.py drift --runtime build/d4/runtime.yaml --arch system.arch.yaml --contracts d4.contracts.yaml --json --out build/d4/drift.json
python3 tools/d4.py registry verify --registry d4.registry.yaml --json --out build/d4/registry.json
python3 tools/d4.py assure --arch system.arch.yaml --src src --src apps --tests tests --iac iac --iac compose --contracts d4.contracts.yaml --ewp docs/planning/d4-v17.ewp.yaml --evidence docs/planning/d4-v17.evidence.yaml --agents d4.agents.yaml --execution docs/planning/d4-v17.execution.yaml --snapshot build/d4/runtime.yaml --out build/d4/assure.json --json
python3 tools/d4.py policy validate --policy d4.policy.yaml
python3 tools/d4.py conformance --policy d4.policy.yaml --assurance build/d4/assure.json --json --out build/d4/conformance.json
python3 tools/d4.py portfolio --registry d4.registry.yaml --assurance build/d4/assure.json --runtime build/d4/runtime.yaml --policy d4.policy.yaml --json --out build/d4/portfolio.json
```

## Running the platform foundation

```bash
cd compose && cp .env.example .env && bash verify-foundation.sh
```

See [`compose/README.md`](compose/README.md). The DEC-DP-013 pre-build gate is
satisfied: spike stages 1–3 plus the foundation verification all pass —
[`docs/spikes/`](docs/spikes/).

## Documentation and agent access

With the `apps` and `compute` profiles running:

- Documentation site: <http://127.0.0.1:8086>
- Documentation MCP (agents): <http://127.0.0.1:8087/mcp>
- Cube semantic API: <http://127.0.0.1:14000>
- Metabase BI: <http://127.0.0.1:13001>
- OpenLineage lineage UI (Marquez): <http://127.0.0.1:13003>
- Supabase Studio / API gateway: <http://127.0.0.1:54321>
- BaaS web app: <http://127.0.0.1:13005>
- Portainer container UI: <http://127.0.0.1:9002> (HTTPS <https://127.0.0.1:9443>)
- User guide: [`docs/user/index.md`](docs/user/index.md)
- Agent client setup: [`docs/user/agents/mcp.md`](docs/user/agents/mcp.md)

The docs image builds the Zensical site and the read-only MCP index from the
same source tree, so the site and the agent knowledge cannot drift. Connection
recipes for DBCode (Kyuubi, UC PostgreSQL, Kafka, Parquet) live in
[`docs/user/connecting/`](docs/user/connecting/index.md).

Agent instructions live in [`AGENTS.md`](AGENTS.md); feedback between this
project and the d4-docs maintainer travels via `~/repos/agent-comms/`.
