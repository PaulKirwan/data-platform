#!/usr/bin/env python3
"""D4 Multi-Target Compiler (tools/d4_compile.py), v1.0.0.

Implements docs/compiler.md and
specification.md §3–§5: deterministic rendering of `.arch.yaml` sidecars
into Mermaid, Draw.io, and PlantUML diagrams plus traceable tickets.

Exit codes: 0 success, 2 validation/usage, 3 unsupported target/level/focus,
4 I/O error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import xml.sax.saxutils as saxutils
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from d4_model import (  # noqa: E402
    DIAG_CODES,
    GENERATOR,
    ModelError,
    SCHEMA_VERSION,
    SUPPORTED_TARGETS,
    Diag,
    apply_defaults,
    canonical_json,
    check_schema_version,
    collect_entities,
    edge_label,
    is_cross_boundary,
    load_sidecar_file,
    model_sha256,
    node_label,
    node_parts,
    provenance_header,
    render_view,
    sidecar_sha256,
    ticket_items,
    validate_model,
    validate_schema,
)

DEFAULT_SCHEMA = "schema/d4-arch.schema.json"

MERMAID_CLASSDEFS = [
    ("sysBoundary", "fill:#F8FAFC,stroke:#64748B,stroke-width:2px,stroke-dasharray: 4 4,color:#334155"),
    ("container", "fill:#DBEAFE,stroke:#1D4ED8,stroke-width:2px,color:#1E3A8A"),
    ("datastore", "fill:#E0E7FF,stroke:#4338CA,stroke-width:2px,color:#312E81"),
    ("queue", "fill:#FCE7F3,stroke:#BE185D,stroke-width:2px,color:#831843"),
    ("cache", "fill:#CCFBF1,stroke:#0F766E,stroke-width:2px,color:#134E4A"),
    ("component", "fill:#F0F9FF,stroke:#0284C7,stroke-width:1.5px,color:#0C4A6E"),
    ("external", "fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B"),
    ("personInternal", "fill:#DBEAFE,stroke:#1D4ED8,stroke-width:2px,color:#1E3A8A"),
    ("personExternal", "fill:#FEF3C7,stroke:#B45309,stroke-width:2px,color:#78350F"),
    ("deprecated", "fill:#F1F5F9,stroke:#94A3B8,stroke-width:2px,stroke-dasharray: 4 2,color:#64748B"),
]

# ------------------------------------------------------------------- helpers


def esc(text: str) -> str:
    """Escape &, <, > for HTML-ish contexts."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def esc_attr(text: str) -> str:
    return saxutils.escape(text, {'"': "&quot;"})


def xml_attr(html_escaped: str) -> str:
    """Attribute-escape an already HTML-escaped label (only quotes remain raw)."""
    return html_escaped.replace('"', "&quot;")


def sanitize_alias(eid: str) -> str:
    alias = eid.replace(".", "_").replace("-", "_")
    if alias and alias[0].isdigit():
        alias = "N_" + alias
    return alias


def assign_aliases(ids: List[str]) -> Dict[str, str]:
    aliases: Dict[str, str] = {}
    used: Dict[str, int] = {}
    for eid in sorted(ids):
        base = sanitize_alias(eid)
        if base in used:
            used[base] += 1
            aliases[eid] = f"{base}_{used[base]}"
        else:
            used[base] = 1
            aliases[eid] = base
    return aliases


def html_label(entity: Dict[str, Any], escape: bool = True) -> str:
    parts = node_parts(entity)
    rendered: List[str] = []
    for role, text in parts:
        if escape:
            text = esc(text)
        if role in ("boundary", "id"):
            rendered.append(f"<code>{text}</code>")
        elif role == "title":
            rendered.append(f"<b>{text}</b>")
        elif role == "stereotype":
            rendered.append(f"<i>[{text}]</i>")
        else:  # standards — plain, emoji-prefixed (contract §6.2)
            rendered.append(f"🏷️ {text}")
    return "<br/>".join(rendered)


def visual_class(entity: Dict[str, Any]) -> str:
    kind = entity.get("kind")
    status = entity.get("status", "active")
    if status == "deprecated":
        return "deprecated"
    if kind == "SYS":
        return "sysBoundary"
    if kind == "CNT":
        return {"database": "datastore", "queue": "queue", "cache": "cache"}.get(
            entity.get("type", ""), "container")
    if kind == "CMP":
        return "component"
    if kind == "EXT":
        return "external"
    if kind == "PER":
        return "personExternal" if entity.get("type") == "external_person" else "personInternal"
    return "component"


def load_and_validate(arch_path: str, schema_path: Optional[str]) -> Tuple[Dict[str, Any], List[Diag]]:
    warnings: List[Diag] = []
    model = load_sidecar_file(arch_path)
    schema = schema_path or DEFAULT_SCHEMA
    if not os.path.isabs(schema):
        # repo-root relative: tools/ is directly below the repository root.
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        candidate = os.path.join(repo_root, schema)
        if os.path.exists(candidate):
            schema = candidate
    schema_diags = validate_schema(model, schema, arch_path)
    errors = [d for d in schema_diags if d.severity == "error"]
    if errors:
        raise ModelError(errors[0])
    warnings.extend(d for d in schema_diags if d.severity == "warning")
    warnings.extend(check_schema_version(model, arch_path))
    apply_defaults(model)
    model_diags = validate_model(model, arch_path)
    model_errors = [d for d in model_diags if d.severity == "error"]
    if model_errors:
        raise ModelError(model_errors[0])
    warnings.extend(d for d in model_diags if d.severity == "warning")
    return model, warnings


# ------------------------------------------------------------ adapter mermaid


def render_mermaid(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]],
                   model: Dict[str, Any], level: int, focus: Optional[str]) -> str:
    sys_id = model["system"]["id"]
    all_ids = [n["id"] for n in nodes]
    aliases = assign_aliases(all_ids)
    sys_node = next((n for n in nodes if n["kind"] == "SYS"), None)

    lines: List[str] = []
    lines.append("flowchart TD")
    for name, style in MERMAID_CLASSDEFS:
        lines.append(f"  classDef {name} {style}")

    def boundary_label(entity: Dict[str, Any]) -> str:
        return f"[{entity['id']}] {entity.get('name', '')}"

    if level == 1:
        lines.append(f'  {aliases[sys_id]}["{esc(boundary_label(sys_node))}"]:::sysBoundary')
        for n in nodes:
            if n["kind"] != "SYS":
                lines.append(f'  {aliases[n["id"]]}["{html_label(n)}"]:::{visual_class(n)}')
    elif level == 2:
        contained = [n for n in nodes if n["kind"] == "CNT"]
        outside = [n for n in nodes if n["kind"] not in ("SYS", "CNT")]
        lines.append(f'  subgraph {aliases[sys_id]}["{esc(boundary_label(sys_node))}"]')
        for n in contained:
            lines.append(f'    {aliases[n["id"]]}["{html_label(n)}"]:::{visual_class(n)}')
        lines.append("  end")
        for n in outside:
            lines.append(f'  {aliases[n["id"]]}["{html_label(n)}"]:::{visual_class(n)}')
    else:  # level 3
        focus_node = next(n for n in nodes if n["id"] == focus)
        contained = [n for n in nodes if n["kind"] == "CMP"]
        outside = [n for n in nodes if n["kind"] not in ("SYS", "CMP")]
        lines.append(f'  subgraph {aliases[focus]}["{esc(boundary_label(focus_node))}"]')
        for n in contained:
            lines.append(f'    {aliases[n["id"]]}["{html_label(n)}"]:::{visual_class(n)}')
        lines.append("  end")
        for n in outside:
            lines.append(f'  {aliases[n["id"]]}["{html_label(n)}"]:::{visual_class(n)}')

    # class assignment for the boundary alias (L2/L3 subgraph styling)
    if level in (2, 3):
        boundary_id = sys_id if level == 2 else focus
        boundary_entity = (sys_node if level == 2
                           else next(n for n in nodes if n["id"] == focus))
        cls = "deprecated" if boundary_entity.get("status", "active") == "deprecated" else "sysBoundary"
        lines.append(f"  class {aliases[boundary_id]} {cls}")

    edge_index = 0
    for edge in edges:
        arrow = "-->" if edge["sync"] else "-.->"
        label = esc(edge_label(edge))
        lines.append(
            f'  {aliases[edge["source"]]} {arrow}|"{label}"| {aliases[edge["target"]]}')
        if edge["cross_boundary"]:
            lines.append(
                f"  linkStyle {edge_index} stroke:#DC2626,stroke-width:2px,color:#DC2626")
        edge_index += 1

    body = "\n".join(lines) + "\n"
    header = provenance_header(model, "mermaid", level, focus)
    return f"%% {header}\n{body}"


# ------------------------------------------------------------- adapter drawio


DRAWIO_STYLES = {
    "sysBoundary": "rounded=1;dashed=1;dashPattern=4 4;fillColor=#F8FAFC;strokeColor=#64748B;fontColor=#334155;",
    "container": "rounded=1;fillColor=#DBEAFE;strokeColor=#1D4ED8;strokeWidth=2;fontColor=#1E3A8A;",
    "datastore": "shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=15;fillColor=#E0E7FF;strokeColor=#4338CA;strokeWidth=2;fontColor=#312E81;",
    "queue": "shape=hexagon;perimeter=hexagonPerimeter2;fixedSize=1;fillColor=#FCE7F3;strokeColor=#BE185D;strokeWidth=2;fontColor=#831843;",
    "cache": "shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=15;fillColor=#CCFBF1;strokeColor=#0F766E;strokeWidth=2;fontColor=#134E4A;",
    "component": "rounded=0;fillColor=#F0F9FF;strokeColor=#0284C7;strokeWidth=1.5;fontColor=#0C4A6E;",
    "external": "rounded=0;fillColor=#F1F5F9;strokeColor=#475569;strokeWidth=2;fontColor=#1E293B;",
    "personInternal": "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;outlineConnect=0;fillColor=#DBEAFE;strokeColor=#1D4ED8;strokeWidth=2;fontColor=#1E3A8A;",
    "personExternal": "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;outlineConnect=0;fillColor=#FEF3C7;strokeColor=#B45309;strokeWidth=2;fontColor=#78350F;",
    "deprecated": "dashed=1;dashPattern=4 2;fillColor=#F1F5F9;strokeColor=#94A3B8;fontColor=#64748B;",
}


def render_drawio(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]],
                  model: Dict[str, Any], level: int, focus: Optional[str]) -> str:
    sys_id = model["system"]["id"]
    aliases = assign_aliases([n["id"] for n in nodes])
    header = provenance_header(model, "drawio", level, focus)
    sys_node = next((n for n in nodes if n["kind"] == "SYS"), None)
    if level == 3:
        boundary_id = f"b-{sanitize_alias(focus)}"
        boundary_entity = next(n for n in nodes if n["id"] == focus)
    else:
        boundary_id = f"b-{sanitize_alias(sys_id)}"
        boundary_entity = sys_node

    if level == 1:
        contained: List[Dict[str, Any]] = [sys_node]
        outside: List[Dict[str, Any]] = [n for n in nodes if n["kind"] != "SYS"]
    else:
        if level == 2:
            contained = [n for n in nodes if n["kind"] == "CNT"]
        else:
            contained = [n for n in nodes if n["kind"] == "CMP"]
        boundary_alias = sys_id if level == 2 else focus
        outside = [n for n in nodes if n["kind"] != "SYS"
                   and n["id"] not in {c["id"] for c in contained}
                   and n["id"] != boundary_alias]

    cells: List[str] = []
    cells.append('        <mxCell id="0"/>')
    cells.append('        <mxCell id="1" parent="0"/>')

    if level in (2, 3):
        label = f"[{boundary_entity['id']}] {boundary_entity.get('name', '')}"
        style = DRAWIO_STYLES["deprecated" if boundary_entity.get("status") == "deprecated"
                              else "sysBoundary"]
        cells.append(
            f'        <mxCell id="{boundary_id}" value="{esc_attr(label)}" '
            f'style="{style}html=1;whiteSpace=wrap;" vertex="1" parent="1">'
            f'<mxGeometry x="40" y="40" width="560" height="400" as="geometry"/></mxCell>')

    def add_node(entity: Dict[str, Any], x: float, y: float, parent: str) -> None:
        cid = f"n-{sanitize_alias(entity['id'])}"
        style = DRAWIO_STYLES[visual_class(entity)] + "html=1;whiteSpace=wrap;"
        label = esc_attr(html_label(entity, escape=False).replace("<br/>", "<br>"))
        cells.append(
            f'        <mxCell id="{cid}" value="{label}" style="{style}" '
            f'vertex="1" parent="{parent}">'
            f'<mxGeometry x="{int(x)}" y="{int(y)}" width="240" height="100" as="geometry"/>'
            f"</mxCell>")

    for i, node in enumerate(contained):
        col, row = i % 2, i // 2
        x = 80 + col * (240 + 40)
        y = 80 + row * (100 + 40)
        add_node(node, x, y, "1" if level == 1 else boundary_id)

    for i, node in enumerate(outside):
        y = 40 + i * 140
        add_node(node, 680, y, "1")

    for i, edge in enumerate(edges):
        eid = "e-" + "-".join(edge["rel_ids"]).lower()
        style = "edgeStyle=orthogonalEdgeStyle;rounded=1;"
        style += "endArrow=block;endFill=1;" if edge["sync"] else "dashed=1;endArrow=open;endFill=0;"
        if edge["cross_boundary"]:
            style += "strokeColor=#DC2626;strokeWidth=2;"
        if edge["status"] == "deprecated":
            style += "dashed=1;strokeColor=#94A3B8;fontColor=#64748B;"
        label = esc_attr(edge_label(edge))
        cells.append(
            f'        <mxCell id="{eid}" value="{label}" style="{style}" '
            f'edge="1" parent="1" source="n-{sanitize_alias(edge["source"])}" '
            f'target="n-{sanitize_alias(edge["target"])}">'
            f'<mxGeometry relative="1" as="geometry"/></mxCell>')

    body = "\n".join(cells)
    return (
        f'<mxfile host="d4" agent="{GENERATOR}" version="24.0.0">\n'
        f'  <!-- {header} -->\n'
        f'  <diagram id="d4" name="[{model["system"]["id"]}] L{level}">\n'
        f'    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1"\n'
        f'                  tooltips="1" connect="1" arrows="1" fold="1" page="1"\n'
        f'                  pageScale="1" pageWidth="1169" pageHeight="827" math="0" shadow="0">\n'
        f"      <root>\n{body}\n      </root>\n"
        f"    </mxGraphModel>\n  </diagram>\n</mxfile>\n"
    )


# ------------------------------------------------------------ adapter plantuml

PLANTUML_TAG_BLOCK = """AddElementTag("d4_container", $bgColor="#DBEAFE", $borderColor="#1D4ED8", $fontColor="#1E3A8A")
AddElementTag("d4_db", $bgColor="#E0E7FF", $borderColor="#4338CA", $fontColor="#312E81", $shape=Cylinder())
AddElementTag("d4_queue", $bgColor="#FCE7F3", $borderColor="#BE185D", $fontColor="#831843", $shape=Queue())
AddElementTag("d4_cache", $bgColor="#CCFBF1", $borderColor="#0F766E", $fontColor="#134E4A", $shape=Cylinder())
AddElementTag("d4_component", $bgColor="#F0F9FF", $borderColor="#0284C7", $fontColor="#0C4A6E")
AddElementTag("d4_ext", $bgColor="#F1F5F9", $borderColor="#475569", $fontColor="#1E293B")
AddElementTag("d4_person_internal", $bgColor="#DBEAFE", $borderColor="#1D4ED8", $fontColor="#1E3A8A")
AddElementTag("d4_person_external", $bgColor="#FEF3C7", $borderColor="#B45309", $fontColor="#78350F")
AddElementTag("d4_deprecated", $bgColor="#F1F5F9", $borderColor="#94A3B8", $fontColor="#64748B", $borderStyle=DashedLine())
AddRelTag("async", $lineStyle=DashedLine())
AddRelTag("cross_boundary", $lineColor="#DC2626", $textColor="#DC2626")
AddRelTag("deprecated", $lineColor="#94A3B8", $textColor="#64748B", $lineStyle=DashedLine())"""


def plantuml_label(entity: Dict[str, Any]) -> str:
    text = node_label(entity).split("\n")
    label = f"[{entity['id']}] {entity.get('name', '')}"
    if entity.get("status", "active") != "active":
        label += " " + ("(planned)" if entity["status"] == "planned" else "(deprecated)")
    return label


def plantuml_tech(entity: Dict[str, Any]) -> str:
    kind = entity.get("kind")
    if kind == "PER":
        return entity.get("type", "")
    if kind == "EXT":
        return entity.get("type", "")
    tech = entity.get("tech_stack") or []
    return f"{entity.get('type', '')}; {', '.join(tech)}" if tech else entity.get("type", "")


def plantuml_desc(entity: Dict[str, Any]) -> str:
    standards = entity.get("standards") or []
    return f"Standards: {', '.join(standards)}" if standards else ""


def render_plantuml(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]],
                    model: Dict[str, Any], level: int, focus: Optional[str]) -> str:
    sys_id = model["system"]["id"]
    entities = {n["id"]: n for n in nodes}
    aliases = assign_aliases([n["id"] for n in nodes])
    header = provenance_header(model, "plantuml", level, focus)
    include = "<C4/C4_Container>" if level in (1, 2) else "<C4/C4_Component>"

    lines: List[str] = ["@startuml", f"!include {include}", "", PLANTUML_TAG_BLOCK, ""]

    def tag_for(entity: Dict[str, Any]) -> str:
        if entity.get("status") == "deprecated":
            return "d4_deprecated"
        kind = entity.get("kind")
        if kind == "SYS":
            return ""
        if kind == "CNT":
            return {"database": "d4_db", "queue": "d4_queue", "cache": "d4_cache"}.get(
                entity.get("type", ""), "d4_container")
        if kind == "CMP":
            return "d4_component"
        if kind == "EXT":
            return "d4_ext"
        if kind == "PER":
            return "d4_person_external" if entity.get("type") == "external_person" \
                else "d4_person_internal"
        return ""

    def person_macro(entity: Dict[str, Any]) -> str:
        return "Person_Ext" if entity.get("type") == "external_person" else "Person"

    def node_decl(entity: Dict[str, Any]) -> List[str]:
        eid = entity["id"]
        alias = aliases[eid]
        tag = tag_for(entity)
        tags = f', $tags="{tag}"' if tag else ""
        kind = entity.get("kind")
        out: List[str] = []
        if kind == "SYS":
            if level == 1:
                out.append(f'System({alias}, "[{eid}] {entity["name"]}"{tags})')
            return out
        if kind == "EXT":
            out.append(f'System_Ext({alias}, "{plantuml_label(entity)}", '
                       f'"{entity.get("type", "")}"{tags})')
            return out
        if kind == "PER":
            out.append(f'{person_macro(entity)}({alias}, "{plantuml_label(entity)}"{tags})')
            return out
        tech = plantuml_tech(entity)
        desc = plantuml_desc(entity)
        desc_part = f', "{desc}"' if desc else ""
        if kind == "CNT":
            if level == 1:
                out.append(f'System({alias}, "{plantuml_label(entity)}", "{tech}"{desc_part}{tags})')
            elif level == 2:
                macro = {"database": "ContainerDb", "queue": "ContainerQueue"}.get(
                    entity.get("type", ""), "Container")
                out.append(f'{macro}({alias}, "{plantuml_label(entity)}", "{tech}"{desc_part}{tags})')
            else:  # L3 collapsed sibling
                out.append(f'Container({alias}, "{plantuml_label(entity)}", "{tech}"{desc_part}{tags})')
        elif kind == "CMP":
            out.append(f'Component({alias}, "{plantuml_label(entity)}", "{tech}"{desc_part}{tags})')
        return out

    if level == 1:
        sys_node = next(n for n in nodes if n["kind"] == "SYS")
        lines.append(f'System({aliases[sys_id]}, "[{sys_id}] {sys_node["name"]}")')
        for n in nodes:
            if n["kind"] != "SYS":
                lines.extend(node_decl(n))
    elif level == 2:
        sys_node = next(n for n in nodes if n["kind"] == "SYS")
        cnts = [n for n in nodes if n["kind"] == "CNT"]
        others = [n for n in nodes if n["kind"] not in ("SYS", "CNT")]
        lines.append(f'System_Boundary({aliases[sys_id]}, "[{sys_id}] {sys_node["name"]}") {{')
        for n in cnts:
            out = node_decl(n)
            for line in out:
                lines.append(f"  {line}")
        lines.append("}")
        for n in others:
            lines.extend(node_decl(n))
    else:
        focus_node = next(n for n in nodes if n["id"] == focus)
        cmps = [n for n in nodes if n["kind"] == "CMP"]
        others = [n for n in nodes if n["kind"] not in ("SYS", "CMP")]
        lines.append(f'Container_Boundary({aliases[focus]}, "[{focus}] {focus_node["name"]}") {{')
        for n in cmps:
            out = node_decl(n)
            for line in out:
                lines.append(f"  {line}")
        lines.append("}")
        for n in others:
            lines.extend(node_decl(n))

    lines.append("")
    for edge in edges:
        tags = []
        if not edge["sync"]:
            tags.append("async")
        if edge["cross_boundary"]:
            tags.append("cross_boundary")
        if edge["status"] == "deprecated":
            tags.append("deprecated")
        tag_part = f', $tags="{", ".join(tags)}"' if tags else ""
        label = edge_label(edge)
        proto = edge["protocols"][0] if edge["protocols"] else ""
        lines.append(f'Rel({aliases[edge["source"]]}, {aliases[edge["target"]]}, '
                     f'"{label}", "{proto}"{tag_part})')

    body = "\n".join(lines) + "\n"
    return f"' {header}\n{body}"


# ---------------------------------------------------------------- tickets


def render_tickets(model: Dict[str, Any]) -> str:
    lines: List[str] = ["# D4 Work Breakdown", ""]
    for item in ticket_items(model):
        lines.append(f"## {item['title']}")
        lines.append(f"**Type:** {item['type']}")
        lines.append(f"**Status:** {item['status']}")
        lines.append(f"**Traceability:** `{item['id']}`")
        if item["description"]:
            lines.append(f"**Description:** {item['description']}")
        if item["standards"]:
            lines.append(f"**Standards:** {', '.join(item['standards'])}")
        if item["kind"] == "REL":
            lines.append(f"**Required annotation:** `{item['annotation']}`")
            lines.append(f"**Required test name:** `{item['test_name']}`")
        else:
            lines.append(f"**Required annotation:** `{item['annotation']}`")
        lines.append("**Acceptance criteria:**")
        lines.append("- [ ] Implement the behaviour described above.")
        lines.append(f"- [ ] Add `{item['annotation']}` to the implementation.")
        if item["kind"] == "REL":
            lines.append(f"- [ ] Add a contract/integration test named `{item['test_name']}`.")
        else:
            lines.append("- [ ] Add a test referencing the ID.")
        lines.append("")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------- CLI


def write_out(path: str, content: str) -> None:
    if path == "-":
        sys.stdout.write(content)
        return
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="d4_compile.py",
                                     description="D4 deterministic compiler v1.0.0")
    parser.add_argument("--version", action="version", version=GENERATOR)
    sub = parser.add_subparsers(dest="command")

    p_render = sub.add_parser("render", help="render a diagram")
    p_render.add_argument("--arch", required=True)
    p_render.add_argument("--target", required=True,
                          help="mermaid | drawio | plantuml")
    p_render.add_argument("--level", required=True, type=int, help="1 | 2 | 3")
    p_render.add_argument("--focus", default=None, help="CNT-ID, required for level 3")
    p_render.add_argument("--out", required=True)
    p_render.add_argument("--schema", default=None)
    p_render.add_argument("--json", action="store_true")

    p_tickets = sub.add_parser("tickets", help="generate work breakdown")
    p_tickets.add_argument("--arch", required=True)
    p_tickets.add_argument("--out", required=True)
    p_tickets.add_argument("--schema", default=None)
    p_tickets.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help(sys.stderr)
        return 2

    try:
        model, _warnings = load_and_validate(args.arch, args.schema)
    except ModelError as exc:
        diag = exc.diag
        msg = json.dumps({"status": "error", "diagnostics": [diag.to_dict()]}) \
            if args.json else f"[{diag.code}] {diag.message}"
        print(msg, file=sys.stderr)
        return 2

    if args.command == "tickets":
        try:
            write_out(args.out, render_tickets(model))
        except OSError as exc:
            diag = Diag(DIAG_CODES["io"], "error", f"I/O error: {exc}")
            msg = json.dumps({"status": "error", "diagnostics": [diag.to_dict()]}) \
                if args.json else f"[{diag.code}] {diag.message}"
            print(msg, file=sys.stderr)
            return 4
        if args.json:
            print(json.dumps({"status": "ok", "tickets": len(ticket_items(model)),
                              "out": args.out}))
        return 0

    # render mode
    if args.target not in SUPPORTED_TARGETS:
        diag = Diag(DIAG_CODES["target"], "error",
                    f"unsupported target {args.target!r}; supported: "
                    + ", ".join(SUPPORTED_TARGETS))
        if args.target == "structurizr":
            diag.message = ("structurizr is Planned — not implemented in v1.0; "
                            "see specification.md §1.1")
        msg = json.dumps({"status": "error", "diagnostics": [diag.to_dict()]}) \
            if args.json else f"[{diag.code}] {diag.message}"
        print(msg, file=sys.stderr)
        return 3
    if args.level not in (1, 2, 3):
        diag = Diag(DIAG_CODES["focus"], "error", f"invalid level {args.level}")
        msg = json.dumps({"status": "error", "diagnostics": [diag.to_dict()]}) \
            if args.json else f"[{diag.code}] {diag.message}"
        print(msg, file=sys.stderr)
        return 3
    if args.level == 3 and not args.focus:
        diag = Diag(DIAG_CODES["focus"], "error", "--focus is required for --level 3")
        msg = json.dumps({"status": "error", "diagnostics": [diag.to_dict()]}) \
            if args.json else f"[{diag.code}] {diag.message}"
        print(msg, file=sys.stderr)
        return 3
    if args.level in (1, 2) and args.focus:
        diag = Diag(DIAG_CODES["focus"], "error", "--focus is forbidden for levels 1 and 2")
        msg = json.dumps({"status": "error", "diagnostics": [diag.to_dict()]}) \
            if args.json else f"[{diag.code}] {diag.message}"
        print(msg, file=sys.stderr)
        return 3

    try:
        nodes, edges = render_view(model, args.level, args.focus)
    except ModelError as exc:
        diag = exc.diag
        msg = json.dumps({"status": "error", "diagnostics": [diag.to_dict()]}) \
            if args.json else f"[{diag.code}] {diag.message}"
        print(msg, file=sys.stderr)
        return 2

    if args.target == "mermaid":
        content = render_mermaid(nodes, edges, model, args.level, args.focus)
    elif args.target == "drawio":
        content = render_drawio(nodes, edges, model, args.level, args.focus)
    else:
        content = render_plantuml(nodes, edges, model, args.level, args.focus)

    try:
        write_out(args.out, content)
    except OSError as exc:
        diag = Diag(DIAG_CODES["io"], "error", f"I/O error: {exc}")
        msg = json.dumps({"status": "error", "diagnostics": [diag.to_dict()]}) \
            if args.json else f"[{diag.code}] {diag.message}"
        print(msg, file=sys.stderr)
        return 4

    if args.json:
        print(json.dumps({
            "status": "ok",
            "target": args.target,
            "level": args.level,
            "focus": args.focus,
            "nodes": len(nodes),
            "edges": len(edges),
            "model_sha256": model_sha256(model, args.target, args.level, args.focus),
            "out": args.out,
        }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
