# Project Agent Instructions

This project uses **D4 — Decomposable Diagram-Driven Documentation**.

## Read first

- [D4 skill](https://github.com/PaulKirwan/d4-docs/blob/main/skills/d4/SKILL.md)
- [Architecture notes](docs/architecture/overview.md)
- [Agent engineering and coding standards](docs/reference/standards/agent-coding-standards.md)
- [`system.arch.yaml`](system.arch.yaml)

## Order of work (mandatory)

1. **Complete the D4 work before any coding.** For every change, first update
   `system.arch.yaml`, the hand-written architecture/decision/ops docs,
   contracts and EWP/planning artifacts, then recompile views and tickets and
   run the D4 gates (`d4_doctor`, compiler, linter). Start implementation only
   after the D4 artifacts are consistent and green.
2. **Maintain the planning docs.** Keep `docs/planning/plan.md`, `tasks.md`,
   `progress.md`, `status.md`, `docs/evidence/`, the relevant EWP/evidence/execution files and
   generated `tickets.md` current before declaring work complete. Never rely
   on chat, status/spike pages or commit messages as the tracking record.

## Mandatory TDD and engineering standards

- **Strict TDD red → green → refactor is mandatory** for every behavioral
  change in src domains, pipelines, scripts and web-app client code: write the focused
  failing test first, implement the minimal change to pass and then refactor
  with tests green. Never weaken, delete or skip tests to pass.
- Follow the detailed stack rules in
  [`docs/reference/standards/agent-coding-standards.md`](docs/reference/standards/agent-coding-standards.md):
  Python/FastAPI conventions, Spark/Flink/Kafka/Iceberg data rules, PostgreSQL
  and durable-state rules, vanilla ES-module web client safety, contract and
  compatibility checks, OTLP/audit/security rules, Compose/Bash/IaC hygiene and
  D4 documentation governance.
- Security tests for auth/RBAC denials, redaction, contract/DQ failures and
  fail-closed paths are required alongside positive tests.

## Documentation MCP

When the docs services are running, point MCP-capable agents at
`http://127.0.0.1:8087/mcp` before changing the platform. The server is
read-only and exposes the user guide, architecture, decisions and connection
catalog. Start it with:

```bash
cd compose && docker compose --profile apps --profile compute up -d docs docs-mcp
```

Use `platform_overview` first, then `search_docs`/`fetch_doc`,
`get_architecture_entity`, `get_connection_recipe` and
`get_data_product_guide`. The server reports `active` versus `planned`
capabilities; do not assume a planned capability exists.

## Rules

- The `.arch.yaml` sidecar is the source of truth. Never hand-edit generated
  `.mmd`, `.drawio`, `.puml`, `.dsl`, or `.svg` artifacts.
- D4 v2.14.0 supports Mermaid, Draw.io, PlantUML, Structurizr, Markdown pages,
  architecture indexes, layered Draw.io layout (with fixed-size Draw.io actor
  glyphs and companion labels), named/filtered views, themes (including
  print-friendly cross-boundary width and the optional `themes/classic.yaml`),
  governed-intent artifacts, a cross-sidecar registry, docs publishing checks,
  risk policy (`d4.policy.yaml`), scoped warning budgets, operational
  conformance and policy-annotated portfolio. The sidecar schema remains
  `1.0`.
- The documentation site presents tabbed multi-format diagrams (Draw.io SVG,
  PlantUML render, Structurizr render, Mermaid, PlantUML source and
  Structurizr DSL) generated from the committed D4 artifacts by
  `scripts/docs/prepare-docs-site.py`.
- Keep IDs, statuses, types, and annotations consistent with the D4
  specification. The anatomy theme follows the v2.12+ candidate tokens
  (monochrome tints, `auto_node_height`, `display_width`) and the v2.13/v2.14
  shared label metrics and monospace/padding-aware width estimates.
- Run the compiler after sidecar changes and the linter before declaring work
  done.
- Do not commit secrets or customer data in the sidecar or docs.

## Commands

```bash
python3 tools/d4_doctor.py --arch system.arch.yaml --config d4.config.yaml
python3 scripts/d4/compile-all.py --arch system.arch.yaml --config d4.config.yaml --views d4.views.yaml
bash scripts/d4/export-architecture-svg.sh   # after sidecar changes (draw.io CLI)
bash scripts/d4/render-puml-svgs.sh          # PlantUML SVG tab renders (Docker)
bash scripts/d4/render-structurizr-svgs.sh   # Structurizr SVG/key renders (Docker)
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
python3 scripts/docs/check-docs-nav.py --arch system.arch.yaml --config d4.config.yaml --zensical zensical.toml
python3 d4_linter.py --arch system.arch.yaml --config d4.config.yaml --views d4.views.yaml --strict-tickets
python3 tools/d4.py contracts validate --contracts d4.contracts.yaml --arch system.arch.yaml
python3 tools/d4.py ewp validate --ewp docs/planning/registry.ewp.yaml --arch system.arch.yaml --contracts d4.contracts.yaml --evidence docs/planning/registry.evidence.yaml
python3 tools/d4.py evidence validate --evidence docs/planning/registry.evidence.yaml --arch system.arch.yaml --ewp docs/planning/registry.ewp.yaml --contracts d4.contracts.yaml
python3 tools/d4.py policy validate --policy d4.policy.yaml
python3 tools/d4.py conformance --policy d4.policy.yaml --assurance build/d4/assure.json --json
python3 tools/d4.py portfolio --registry d4.registry.yaml --assurance build/d4/assure.json --runtime build/d4/runtime.yaml --policy d4.policy.yaml --json
```

`d4.config.yaml` is the source of the default source, test, IaC and docs roots;
do not repeat them on every command unless you are overriding them.
