# Architecture Documentation

The source of truth is [`../../system.arch.yaml`](../../system.arch.yaml).
Diagrams in this directory are compiled views; never edit them by hand.
D4 **2.3.1** tooling compiles them; project roots and `docs_dir` live in
[`../../d4.config.yaml`](../../d4.config.yaml).

Start with the generated landing page: [`index.md`](index.md) — it embeds the
L1 system-context view and links every declared view.

## Documentation domains

The hand-written documentation is organized by logical platform domain under
[`../domains/`](../domains/index.md), with shared start pages under
[`../start/`](../start/getting-started.md), shared connection guidance under
[`../connecting/`](../connecting/index.md), reference pages under
[`../reference/`](../reference/versions.md), and evidence under
[`../evidence/`](../evidence/project-git-deployment.md). The documentation site
also publishes a synced control-plane architecture snapshot under
[`../domains/delivery/control-plane/`](../domains/delivery/control-plane/index.md).

## Human-readable views

Every view has a compiled Markdown page with the diagram embedded — start
here for review:

| View | Zoom | Focus | Page |
| :--- | :--- | :--- | :--- |
| Landing page | — | — | [`index.md`](index.md) |
| System context | L1 | — | [`L1.md`](L1.md) |
| Container views | L2 | — | [`L2.md`](L2.md) — data, control and telemetry |
| Spark Compute | L3 | `CNT-SPARK` | [`L3-spark.md`](L3-spark.md) |
| Flink | L3 | `CNT-FLINK` | [`L3-flink.md`](L3-flink.md) |
| Kyuubi SQL Gateway | L3 | `CNT-KYUUBI` | [`L3-kyuubi.md`](L3-kyuubi.md) |
| Trino Query Engine | L3 | `CNT-TRINO` | [`L3-trino.md`](L3-trino.md) |
| Data Pipelines | L3 | `CNT-PIPELINES` | [`L3-pipelines.md`](L3-pipelines.md) |
| Unity Catalog | L3 | `CNT-UC` | [`L3-uc.md`](L3-uc.md) |
| Semantic Layer | L3 | `CNT-SEMANTIC` | [`L3-semantic.md`](L3-semantic.md) |
| Telemetry Collection | L3 | `CNT-TELEMETRY` | [`L3-telemetry.md`](L3-telemetry.md) |
| Agent Runtime | L3 | `CNT-AGENTS` | [`L3-agents.md`](L3-agents.md) |
| Documentation Site | L3 | `CNT-DOCS` | [`L3-docs.md`](L3-docs.md) |
| Platform Deployment and Project Git/CI | L3 | `CNT-DEPLOYMENT` | [`L3-deployment.md`](L3-deployment.md) |
| Cube Core | L3 | `CNT-CUBE` | [`L3-cube.md`](L3-cube.md) |
| Metabase | L3 | `CNT-METABASE` | [`L3-metabase.md`](L3-metabase.md) |
| Platform Portal | L3 | `CNT-PORTAL` | [`L3-portal.md`](L3-portal.md) |
| OpenLineage Lineage Service | L3 | `CNT-LINEAGE` | [`L3-lineage.md`](L3-lineage.md) |
| Supabase Application Backend | L3 | `CNT-SUPABASE` | [`L3-supabase.md`](L3-supabase.md) |
| BaaS Web Application | L3 | `CNT-WEBAPP` | [`L3-webapp.md`](L3-webapp.md) |

Each page embeds the compiled diagram. The repository Markdown pages keep the
D4-generated Mermaid block; the documentation site replaces it with tabs for
all representations of the same view: the Draw.io SVG (authoritative default),
the PlantUML render, the Structurizr render, the Mermaid source, the PlantUML
source and the Structurizr DSL.

## Diagram rendering

The site uses static SVG exports from the four-format D4 artifacts:

```bash
python3 tools/d4_doctor.py --arch system.arch.yaml --config d4.config.yaml
python3 scripts/d4/compile-all.py --arch system.arch.yaml --config d4.config.yaml --views d4.views.yaml
bash scripts/d4/export-architecture-svg.sh
bash scripts/d4/render-puml-svgs.sh
bash scripts/d4/render-structurizr-svgs.sh
bash scripts/docs/build-docs.sh
```

`export-architecture-svg.sh` requires the draw.io desktop CLI (`drawio` on
`PATH`, or set `DRAWIO=/path/to/drawio`). Install from the
[draw.io desktop releases](https://github.com/jgraph/drawio-desktop/releases).
On a headless machine, run it under Xvfb or with an available display.

`render-puml-svgs.sh` renders every `.puml` source to `<stem>.puml.svg` with
the pinned `plantuml/plantuml:1.2024.8` image. `render-structurizr-svgs.sh`
exports every `.dsl` workspace with the pinned
`structurizr/structurizr:2026.09.19` image and renders the exported PlantUML
to `structurizr-<stem>.svg` plus a `structurizr-<stem>-key.svg` notation key.
`build-docs.sh` runs both render steps before `prepare-docs-site.py`.

All SVGs are derived artifacts; do not hand-edit them. `prepare-docs-site.py`
replaces the Mermaid blocks in a staging copy of the architecture pages with
content tabs, so the committed D4 Markdown remains deterministic.

## Compiled artifacts

L1, the four filtered L2 views and L3 views compile to four diagram formats:
Mermaid (`.mmd`), Draw.io (`.drawio`), PlantUML C4 (`.puml`) and Structurizr
(`.dsl`). The combined L2 container view is split into **data**, **access**,
**control** and **telemetry** filtered views (`L2-data`, `L2-access`,
`L2-control`, `L2-telemetry`) declared in `d4.views.yaml`, so no single diagram
carries the full model density; [`L2.md`](L2.md) is the hand-authored landing
page that links all four.

The planning work breakdown (Epic/Story/Integration tasks) is compiled to
[`../planning/tickets.md`](../planning/tickets.md). The telemetry flow
contract is [`../telemetry-schema.md`](../reference/telemetry-schema.md).

## Generate views

```bash
# compile every sidecar target and every named L2 view
python3 scripts/d4/compile-all.py --arch system.arch.yaml --config d4.config.yaml --views d4.views.yaml

# one named view at a time
python3 tools/d4_compile.py render --arch system.arch.yaml \
  --target drawio --level 2 --view VIEW-L2-DATA-DRAWIO \
  --views d4.views.yaml --out docs/architecture/L2-data.drawio

# one L3 target at a time
python3 tools/d4_compile.py render --arch system.arch.yaml \
  --level 3 --focus SYS-DATA-PLATFORM.CNT-SPARK --target mermaid \
  --out docs/architecture/L3-spark.mmd

python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
```

Project roots and `docs_dir` come from `d4.config.yaml`; `compile-all.py` and
the linter discover it next to the sidecar.

All targets are declared in the sidecar's `render_targets` or in
`d4.views.yaml`; compile both after any sidecar change.

## Validation

```bash
python3 d4_linter.py --arch system.arch.yaml --config d4.config.yaml --views d4.views.yaml
```

Cross-boundary `EXT-*` flows are reported as `D4-L031` advisories for security
review on every run.

Structurizr views can additionally be validated with the official CLI:

```bash
docker run --rm -v "$PWD:/workspace" -w /workspace \
  structurizr/structurizr:2026.09.19 validate -w docs/architecture/L2.dsl
```

All declared `.dsl` views validate with the official CLI; the linter's
`D4-L009` duplicate-declaration precheck catches the common failure class
without it.
