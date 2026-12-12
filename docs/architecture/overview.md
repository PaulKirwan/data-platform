# Architecture Documentation

The source of truth is [`../../system.arch.yaml`](../../system.arch.yaml).
Diagrams in this directory are compiled views; never edit them by hand.

Start with the generated landing page: [`index.md`](index.md) — it embeds the
L1 system-context view and links every declared view.

## Human-readable views

Every view has a compiled Markdown page with the diagram embedded — start
here for review:

| View | Zoom | Focus | Page |
| :--- | :--- | :--- | :--- |
| Landing page | — | — | [`index.md`](index.md) |
| System context | L1 | — | [`L1.md`](L1.md) |
| Containers | L2 | — | [`L2.md`](L2.md) |
| Spark Compute | L3 | `CNT-SPARK` | [`L3-spark.md`](L3-spark.md) |
| Data Pipelines | L3 | `CNT-PIPELINES` | [`L3-pipelines.md`](L3-pipelines.md) |
| Unity Catalog | L3 | `CNT-UC` | [`L3-uc.md`](L3-uc.md) |
| Semantic Layer | L3 | `CNT-SEMANTIC` | [`L3-semantic.md`](L3-semantic.md) |
| Telemetry Collection | L3 | `CNT-TELEMETRY` | [`L3-telemetry.md`](L3-telemetry.md) |
| Agent Runtime | L3 | `CNT-AGENTS` | [`L3-agents.md`](L3-agents.md) |
| Documentation Site | L3 | `CNT-DOCS` | [`L3-docs.md`](L3-docs.md) |
| Cube Core | L3 | `CNT-CUBE` | [`L3-cube.md`](L3-cube.md) |
| Metabase | L3 | `CNT-METABASE` | [`L3-metabase.md`](L3-metabase.md) |

Each page embeds the compiled diagram. The repository Markdown pages keep the
D4-generated Mermaid block; the documentation site renders the matching
draw.io SVG export instead.

## Diagram rendering

The site uses static SVG exports of the `.drawio` views:

```bash
python3 scripts/compile-all.py --arch system.arch.yaml
bash scripts/export-architecture-svg.sh
bash scripts/build-docs.sh
```

`export-architecture-svg.sh` requires the draw.io desktop CLI (`drawio` on
`PATH`, or set `DRAWIO=/path/to/drawio`). Install from the
[draw.io desktop releases](https://github.com/jgraph/drawio-desktop/releases).
On a headless machine, run it under Xvfb or with an available display.
The SVGs are derived artifacts; do not hand-edit them. `prepare-docs-site.py`
replaces the Mermaid blocks in a staging copy of the architecture pages, so the
committed D4 Markdown remains deterministic.

## Compiled artifacts

Every view is compiled to four diagram formats: Mermaid (`.mmd`),
Draw.io (`.drawio`), PlantUML C4 (`.puml`), and Structurizr (`.dsl`).

The planning work breakdown (Epic/Story/Integration tasks) is compiled to
[`../planning/tickets.md`](../planning/tickets.md). The telemetry flow
contract is [`../telemetry-schema.md`](../telemetry-schema.md).

## Generate views

```bash
# one target at a time
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 2 --out docs/architecture/L2.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target drawio --level 2 --out docs/architecture/L2.drawio
python3 tools/d4_compile.py render --arch system.arch.yaml --target plantuml --level 2 --out docs/architecture/L2.puml
python3 tools/d4_compile.py render --arch system.arch.yaml --target structurizr --level 2 --out docs/architecture/L2.dsl
python3 tools/d4_compile.py render --arch system.arch.yaml --target markdown --level 2 --out docs/architecture/L2.md
python3 tools/d4_compile.py render --arch system.arch.yaml --level 3 --focus SYS-DATA-PLATFORM.CNT-SPARK --target mermaid --out docs/architecture/L3-spark.mmd
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
```

All targets are declared in the sidecar's `render_targets`; compile every
declared target after any sidecar change.

## Validation

```bash
python3 d4_linter.py --arch system.arch.yaml --src src --src apps --tests tests --iac iac --iac compose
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
