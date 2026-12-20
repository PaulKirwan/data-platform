#!/usr/bin/env python3
"""Prepare a Zensical build tree with tabbed multi-format architecture diagrams.

D4 generates Markdown pages with embedded Mermaid blocks. The documentation
site replaces each architecture page's Mermaid block with content tabs that
show every compiled representation of the same view:

- the draw.io SVG export (authoritative default tab);
- the PlantUML SVG render;
- the Structurizr SVG render (with a link to its notation key);
- the Mermaid source (live-rendered by Zensical's Mermaid integration);
- the PlantUML source;
- the Structurizr DSL source.

The committed D4 Markdown artifacts stay untouched. This script:

1. copies zensical.toml and docs/ into a build staging directory;
2. copies the sidecar to docs/system.arch.yaml so generated links resolve;
3. replaces Mermaid blocks on the architecture pages with tabbed diagrams
   pointing at the matching SVG renders and source artifacts.

Run after `scripts/d4/compile-all.py`, `scripts/d4/export-architecture-svg.sh`,
`scripts/d4/render-puml-svgs.sh` and `scripts/d4/render-structurizr-svgs.sh`.
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
from pathlib import Path

MERMAID_RE = re.compile(r"```mermaid\s*\n.*?\n```", re.DOTALL)

# Pages whose Mermaid block is replaced by the multi-format tabbed diagram.
# Keys are docs-relative paths; values are (asset_prefix, stem, label).
DIAGRAMS = {
    "architecture/index.md": ("architecture", "L1", "System context"),
    "architecture/L1.md": ("architecture", "L1", "System context"),
    "architecture/L2-data.md": ("architecture", "L2-data", "Container view — data plane"),
    "architecture/L2-access.md": ("architecture", "L2-access", "Container view — access and documentation"),
    "architecture/L2-control.md": ("architecture", "L2-control", "Container view — control and delivery"),
    "architecture/L2-telemetry.md": ("architecture", "L2-telemetry", "Container view — telemetry and alerts"),
    "architecture/L3-agents.md": ("architecture", "L3-agents", "Agent Runtime component view"),
    "architecture/L3-cube.md": ("architecture", "L3-cube", "Cube Core component view"),
    "architecture/L3-docs.md": ("architecture", "L3-docs", "Documentation Site component view"),
    "architecture/L3-flink.md": ("architecture", "L3-flink", "Flink component view"),
    "architecture/L3-kyuubi.md": ("architecture", "L3-kyuubi", "Kyuubi component view"),
    "architecture/L3-lineage.md": ("architecture", "L3-lineage", "OpenLineage Lineage Service component view"),
    "architecture/L3-metabase.md": ("architecture", "L3-metabase", "Metabase component view"),
    "architecture/L3-pipelines.md": ("architecture", "L3-pipelines", "Data Pipelines component view"),
    "architecture/L3-portal.md": ("architecture", "L3-portal", "Platform Portal component view"),
    "architecture/L3-semantic.md": ("architecture", "L3-semantic", "Semantic Layer component view"),
    "architecture/L3-spark.md": ("architecture", "L3-spark", "Spark Compute component view"),
    "architecture/L3-supabase.md": ("architecture", "L3-supabase", "Supabase Application Backend component view"),
    "architecture/L3-telemetry.md": ("architecture", "L3-telemetry", "Telemetry Collection component view"),
    "architecture/L3-trino.md": ("architecture", "L3-trino", "Trino Query Engine component view"),
    "architecture/L3-webapp.md": ("architecture", "L3-webapp", "Supabase BaaS Web App component view"),
    "architecture/L3-uc.md": ("architecture", "L3-uc", "Unity Catalog component view"),
    "domains/delivery/control-plane/architecture/index.md": (
        "domains/delivery/control-plane/architecture", "L1", "Control plane system context"
    ),
    "domains/delivery/control-plane/architecture/L1.md": (
        "domains/delivery/control-plane/architecture", "L1", "Control plane system context"
    ),
    "domains/delivery/control-plane/architecture/L2.md": (
        "domains/delivery/control-plane/architecture", "L2", "Control plane container view"
    ),
    "domains/delivery/control-plane/architecture/L3-api.md": (
        "domains/delivery/control-plane/architecture", "L3-api", "Control plane API component view"
    ),
    "domains/delivery/control-plane/architecture/L3-canvas.md": (
        "domains/delivery/control-plane/architecture", "L3-canvas", "Control plane Canvas component view"
    ),
    "domains/delivery/control-plane/architecture/L3-deployer.md": (
        "domains/delivery/control-plane/architecture", "L3-deployer", "Control plane Deployer component view"
    ),
    "domains/delivery/control-plane/architecture/L3-db.md": (
        "domains/delivery/control-plane/architecture", "L3-db", "Control plane Database component view"
    ),
    "domains/delivery/control-plane/architecture/L3-workflow.md": (
        "domains/delivery/control-plane/architecture", "L3-workflow", "Control plane Workflow component view"
    ),
}

def _alt(value: str) -> str:
    return html.escape(value, quote=True)


def drawio_figure(stem: str, alt: str, asset_prefix: str = "architecture") -> str:
    return f"""<figure class="architecture-figure">
  <img class="architecture-diagram" src="/{asset_prefix}/{stem}.svg" alt="{_alt(alt)}">
  <figcaption>
    Draw.io SVG render (authoritative default view). Click the diagram to open
    it; click again to zoom and drag to pan. Open the
    <a href="/{asset_prefix}/{stem}.svg">SVG</a> directly. Sources:
    <a href="/{asset_prefix}/{stem}.drawio">Draw.io</a> ·
    <a href="/{asset_prefix}/{stem}.mmd">Mermaid</a> ·
    <a href="/{asset_prefix}/{stem}.puml">PlantUML</a> ·
    <a href="/{asset_prefix}/{stem}.dsl">Structurizr DSL</a>.
  </figcaption>
</figure>"""


def puml_figure(stem: str, alt: str, asset_prefix: str = "architecture") -> str:
    return f"""<figure class="architecture-figure">
  <img class="architecture-diagram" src="/{asset_prefix}/{stem}.puml.svg" alt="{_alt(alt)} — PlantUML render">
  <figcaption>
    PlantUML C4 render of the same D4 model (D4 palette/tags; PlantUML
    1.2024.8). Open <a href="/{asset_prefix}/{stem}.puml.svg">SVG</a> or
    <a href="/{asset_prefix}/{stem}.puml">PlantUML source</a>.
  </figcaption>
</figure>"""


def structurizr_figure(stem: str, alt: str, asset_prefix: str = "architecture") -> str:
    return f"""<figure class="architecture-figure">
  <img class="architecture-diagram" src="/{asset_prefix}/structurizr-{stem}.svg" alt="{_alt(alt)} — Structurizr render">
  <figcaption>
    Structurizr's rendering of the same model: the D4 palette travels in the
    DSL styles block, while layout and node anatomy are Structurizr's own.
    Open <a href="/{asset_prefix}/structurizr-{stem}.svg">SVG</a>,
    <a href="/{asset_prefix}/structurizr-{stem}-key.svg">notation key</a> or
    <a href="/{asset_prefix}/{stem}.dsl">Structurizr DSL</a>.
  </figcaption>
</figure>"""


def indent_tab_content(content: str, spaces: int = 4) -> str:
    prefix = " " * spaces
    lines = content.rstrip("\n").splitlines()
    return "\n".join(f"{prefix}{line}" for line in lines)


def content_tab(title: str, content: str) -> str:
    return f'=== "{title}"\n{indent_tab_content(content)}'


def fenced_code(language: str, content: str) -> str:
    return f"```{language}\n{content.rstrip()}\n```"


def render_tabs(architecture: Path, stem: str, alt: str, asset_prefix: str = "architecture") -> str:
    required = {
        "Draw.io SVG": architecture / f"{stem}.svg",
        "Draw.io source": architecture / f"{stem}.drawio",
        "Mermaid source": architecture / f"{stem}.mmd",
        "PlantUML source": architecture / f"{stem}.puml",
        "PlantUML SVG": architecture / f"{stem}.puml.svg",
        "Structurizr DSL": architecture / f"{stem}.dsl",
        "Structurizr SVG": architecture / f"structurizr-{stem}.svg",
        "Structurizr notation key SVG": architecture / f"structurizr-{stem}-key.svg",
    }
    missing = [f"{label}: {path.name}" for label, path in required.items()
               if not path.is_file() or path.stat().st_size == 0]
    if missing:
        raise SystemExit(
            "missing rendered architecture artifact(s): "
            + ", ".join(missing)
            + "; run scripts/d4/compile-all.py, scripts/d4/export-architecture-svg.sh, "
            "scripts/d4/render-puml-svgs.sh and scripts/d4/render-structurizr-svgs.sh"
        )

    mmd = (architecture / f"{stem}.mmd").read_text(encoding="utf-8")
    puml = (architecture / f"{stem}.puml").read_text(encoding="utf-8")
    dsl = (architecture / f"{stem}.dsl").read_text(encoding="utf-8")

    tabs = [
        ("Rendered (SVG)", drawio_figure(stem, alt, asset_prefix)),
        ("PlantUML render", puml_figure(stem, alt, asset_prefix)),
        ("Structurizr render", structurizr_figure(stem, alt, asset_prefix)),
        ("Mermaid", fenced_code("mermaid", mmd)),
        ("PlantUML source", fenced_code("plantuml", puml)),
        ("Structurizr DSL", fenced_code("text", dsl)),
    ]
    return "\n\n".join(content_tab(title, content) for title, content in tabs)


def prepare(source: Path, out: Path) -> int:
    docs = source / "docs"
    if not docs.is_dir():
        raise SystemExit(f"docs directory not found: {docs}")
    if not (source / "zensical.toml").is_file():
        raise SystemExit(f"zensical.toml not found in {source}")
    if not (source / "system.arch.yaml").is_file():
        raise SystemExit(f"system.arch.yaml not found in {source}")

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    shutil.copy2(source / "zensical.toml", out / "zensical.toml")
    shutil.copytree(docs, out / "docs")
    shutil.copy2(source / "system.arch.yaml", out / "docs" / "system.arch.yaml")

    replaced = 0
    for rel_page, (asset_prefix, stem, alt) in DIAGRAMS.items():
        md = out / "docs" / rel_page
        if not md.is_file():
            raise SystemExit(f"diagram page missing: {md}")
        architecture = out / "docs" / asset_prefix
        text = md.read_text(encoding="utf-8")
        tabbed = render_tabs(architecture, stem, alt, asset_prefix)
        new_text, count = MERMAID_RE.subn(lambda _match: tabbed, text, count=1)
        if count == 0:
            raise SystemExit(f"no Mermaid block found in {md}")
        md.write_text(new_text, encoding="utf-8")
        replaced += count

    print(
        f"DOCS-SITE-PREP-OK staging={out} svg_blocks={replaced} "
        "format_tabs=6"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="prepare-docs-site.py")
    parser.add_argument("--source", default=".")
    parser.add_argument("--out", default="build/docs-site")
    args = parser.parse_args()
    return prepare(Path(args.source).resolve(), Path(args.out).resolve())


if __name__ == "__main__":
    raise SystemExit(main())
