#!/usr/bin/env python3
"""Prepare a Zensical build tree that renders SVG architecture diagrams.

D4 generates Markdown pages with embedded Mermaid blocks. The documentation
site uses the matching draw.io SVG exports instead, while the committed D4
Markdown artifacts stay untouched. This script:

1. copies zensical.toml and docs/ into a build staging directory;
2. copies the sidecar to docs/system.arch.yaml so generated links resolve;
3. replaces Mermaid blocks on the architecture pages with responsive <img>
   elements that point at the matching SVG export.

Run after `scripts/compile-all.py` and `scripts/export-architecture-svg.sh`.
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

MERMAID_RE = re.compile(r"```mermaid\s*\n.*?\n```", re.DOTALL)
TITLE_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)

# Pages whose Mermaid block is replaced by a draw.io SVG export.
DIAGRAMS = {
    "index.md": ("L1", "System context"),
    "L1.md": ("L1", "System context"),
    "L2-data.md": ("L2-data", "Container view — data plane"),
    "L2-access.md": ("L2-access", "Container view — access and documentation"),
    "L2-control.md": ("L2-control", "Container view — control and delivery"),
    "L2-telemetry.md": ("L2-telemetry", "Container view — telemetry and alerts"),
    "L3-agents.md": ("L3-agents", "Agent Runtime component view"),
    "L3-cube.md": ("L3-cube", "Cube Core component view"),
    "L3-docs.md": ("L3-docs", "Documentation Site component view"),
    "L3-flink.md": ("L3-flink", "Flink component view"),
    "L3-kyuubi.md": ("L3-kyuubi", "Kyuubi component view"),
    "L3-lineage.md": ("L3-lineage", "OpenLineage Lineage Service component view"),
    "L3-metabase.md": ("L3-metabase", "Metabase component view"),
    "L3-pipelines.md": ("L3-pipelines", "Data Pipelines component view"),
    "L3-portal.md": ("L3-portal", "Platform Portal component view"),
    "L3-semantic.md": ("L3-semantic", "Semantic Layer component view"),
    "L3-spark.md": ("L3-spark", "Spark Compute component view"),
    "L3-supabase.md": ("L3-supabase", "Supabase Application Backend component view"),
    "L3-telemetry.md": ("L3-telemetry", "Telemetry Collection component view"),
    "L3-trino.md": ("L3-trino", "Trino Query Engine component view"),
    "L3-webapp.md": ("L3-webapp", "Supabase BaaS Web App component view"),
    "L3-uc.md": ("L3-uc", "Unity Catalog component view"),
}


def figure(stem: str, alt: str) -> str:
    return f"""<figure class="architecture-figure">
  <img class="architecture-diagram" src="/architecture/{stem}.svg" alt="{alt}">
  <figcaption>
    Click the diagram to open it; click again to zoom and drag to pan. Open the
    <a href="/architecture/{stem}.svg">SVG</a> directly for the full-size view.
    Sources: <a href="/architecture/{stem}.drawio">Draw.io</a> ·
    <a href="/architecture/{stem}.mmd">Mermaid</a>
  </figcaption>
</figure>"""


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
    architecture = out / "docs" / "architecture"
    for md in sorted(architecture.glob("*.md")):
        if md.name not in DIAGRAMS:
            continue
        stem, alt = DIAGRAMS[md.name]
        svg = architecture / f"{stem}.svg"
        if not svg.is_file():
            raise SystemExit(
                f"missing SVG export {svg}; run scripts/export-architecture-svg.sh"
            )
        text = md.read_text(encoding="utf-8")
        new_text, count = MERMAID_RE.subn(figure(stem, alt), text, count=1)
        if count == 0:
            raise SystemExit(f"no Mermaid block found in {md}")
        md.write_text(new_text, encoding="utf-8")
        replaced += count

    print(f"DOCS-SITE-PREP-OK staging={out} svg_blocks={replaced}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="prepare-docs-site.py")
    parser.add_argument("--source", default=".")
    parser.add_argument("--out", default="build/docs-site")
    args = parser.parse_args()
    return prepare(Path(args.source).resolve(), Path(args.out).resolve())


if __name__ == "__main__":
    raise SystemExit(main())
