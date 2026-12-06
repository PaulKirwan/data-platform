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
from collections import Counter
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
    placeholder_count,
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
    placeholders = placeholder_count(model)
    if placeholders:
        raise ModelError(Diag(
            DIAG_CODES["placeholder"], "error",
            f"{arch_path} still contains {placeholders} template placeholder(s); "
            "replace {{...}} values before compiling", arch_path))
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
        outside = [n for n in nodes
                   if n["kind"] not in ("SYS", "CMP") and n["id"] != focus]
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
        others = [n for n in nodes
                  if n["kind"] not in ("SYS", "CMP") and n["id"] != focus]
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


# -------------------------------------------------------- adapter structurizr


def dsl_text(value: Any) -> str:
    """Quote a Structurizr DSL string and flatten newlines."""
    return json.dumps(" ".join(str(value).split()), ensure_ascii=False)


def structurizr_label(entity: Dict[str, Any]) -> str:
    label = f"[{entity['id']}] {entity.get('name', '')}"
    status = entity.get("status", "active")
    if status == "planned":
        label += " (planned)"
    elif status == "deprecated":
        label += " (deprecated)"
    return label


def structurizr_description(entity: Dict[str, Any]) -> str:
    desc = entity.get("description") or ""
    standards = entity.get("standards") or []
    if standards:
        standards_text = f"Standards: {', '.join(standards)}"
        desc = f"{desc}; {standards_text}" if desc else standards_text
    return desc


def structurizr_technology(entity: Dict[str, Any]) -> str:
    kind = entity.get("kind")
    if kind in ("EXT", "PER"):
        return entity.get("type", "")
    tech = entity.get("tech_stack") or []
    base = entity.get("type", "")
    return f"{base}; {', '.join(tech)}" if tech else base


def structurizr_tags(entity: Dict[str, Any]) -> str:
    tags: List[str] = []
    kind = entity.get("kind")
    if kind == "SYS":
        tags.append("d4-system")
    elif kind == "CNT":
        tags.append("d4-container")
        if entity.get("type") in ("database", "queue", "cache"):
            tags.append(f"d4-{entity['type']}")
    elif kind == "CMP":
        tags.append("d4-component")
    elif kind == "EXT":
        tags.extend(["d4-external", "External"])
    elif kind == "PER":
        if entity.get("type") == "external_person":
            tags.extend(["d4-person-external", "External"])
        else:
            tags.append("d4-person-internal")
    if entity.get("status") == "deprecated":
        tags.append("d4-deprecated")
    return ",".join(tags)


def render_structurizr(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]],
                       model: Dict[str, Any], level: int, focus: Optional[str]) -> str:
    sys_id = model["system"]["id"]
    sys_node = next((n for n in nodes if n["kind"] == "SYS"), None)
    if sys_node is None:
        sys_node = {"id": sys_id, "kind": "SYS", **model["system"]}
    aliases = assign_aliases(sorted({n["id"] for n in nodes} | {sys_id}))
    header = provenance_header(model, "structurizr", level, focus)

    containers = [n for n in nodes if n["kind"] == "CNT"]
    components = [n for n in nodes if n["kind"] == "CMP"]
    outside = [n for n in nodes if n["kind"] in ("EXT", "PER")]

    lines: List[str] = [
        f"// {header}",
        f"workspace {dsl_text('D4 — ' + sys_node.get('name', sys_id))} "
        f"{dsl_text('Generated by ' + GENERATOR)} {{",
        "  model {",
    ]

    sys_label = structurizr_label(sys_node) if level < 3 else sys_node.get("name", sys_id)
    if level == 1:
        lines.append(
            f"    {aliases[sys_id]} = softwareSystem {dsl_text(sys_label)} "
            f"{dsl_text(structurizr_description(sys_node))} "
            f"{dsl_text(structurizr_tags(sys_node))}"
        )
    else:
        lines.append(
            f"    {aliases[sys_id]} = softwareSystem {dsl_text(sys_label)} "
            f"{dsl_text(structurizr_description(sys_node))} "
            f"{dsl_text(structurizr_tags(sys_node))} {{"
        )
        for container in containers:
            alias = aliases[container["id"]]
            declaration = (
                f"{alias} = container {dsl_text(structurizr_label(container))} "
                f"{dsl_text(structurizr_description(container))} "
                f"{dsl_text(structurizr_technology(container))} "
                f"{dsl_text(structurizr_tags(container))}"
            )
            if level == 3 and container["id"] == focus:
                lines.append(f"      {declaration} {{")
                for component in components:
                    lines.append(
                        f"        {aliases[component['id']]} = component "
                        f"{dsl_text(structurizr_label(component))} "
                        f"{dsl_text(structurizr_description(component))} "
                        f"{dsl_text(structurizr_technology(component))} "
                        f"{dsl_text(structurizr_tags(component))}"
                    )
                lines.append("      }")
            else:
                lines.append(f"      {declaration}")
        lines.append("    }")

    for node in outside:
        alias = aliases[node["id"]]
        if node["kind"] == "EXT":
            lines.append(
                f"    {alias} = softwareSystem {dsl_text(structurizr_label(node))} "
                f"{dsl_text(structurizr_description(node))} "
                f"{dsl_text(structurizr_tags(node))}"
            )
        else:
            lines.append(
                f"    {alias} = person {dsl_text(structurizr_label(node))} "
                f"{dsl_text(structurizr_description(node))} "
                f"{dsl_text(structurizr_tags(node))}"
            )

    for edge in edges:
        tags = ["d4"]
        if not edge["sync"]:
            tags.append("async")
        if edge["cross_boundary"]:
            tags.append("cross_boundary")
        if edge["status"] == "deprecated":
            tags.append("deprecated")
        protocol = "; ".join(edge["protocols"])
        lines.append(
            f"    {aliases[edge['source']]} -> {aliases[edge['target']]} "
            f"{dsl_text(edge_label(edge))} {dsl_text(protocol)} {dsl_text(','.join(tags))}"
        )

    lines.append("  }")
    lines.append("  views {")

    if level == 1:
        view_line = f'    systemContext {aliases[sys_id]} "L1" {{'
    elif level == 2:
        view_line = f'    container {aliases[sys_id]} "L2" {{'
    else:
        view_line = f'    component {aliases[focus]} "L3" {{'
    lines.extend([
        view_line,
        "      include *",
        "      autoLayout tb",
        "    }",
        "    styles {",
    ])
    style_blocks = [
        ("d4-system", ["background \"#F8FAFC\"", "color \"#334155\"",
                       "stroke \"#64748B\"", "border dashed", "shape RoundedBox"]),
        ("d4-container", ["background \"#DBEAFE\"", "color \"#1E3A8A\"",
                          "stroke \"#1D4ED8\"", "shape RoundedBox"]),
        ("d4-database", ["background \"#E0E7FF\"", "color \"#312E81\"",
                         "stroke \"#4338CA\"", "shape Cylinder"]),
        ("d4-queue", ["background \"#FCE7F3\"", "color \"#831843\"",
                      "stroke \"#BE185D\"", "shape Hexagon"]),
        ("d4-cache", ["background \"#CCFBF1\"", "color \"#134E4A\"",
                      "stroke \"#0F766E\"", "shape Cylinder"]),
        ("d4-component", ["background \"#F0F9FF\"", "color \"#0C4A6E\"",
                          "stroke \"#0284C7\"", "shape Component"]),
        ("d4-external", ["background \"#F1F5F9\"", "color \"#1E293B\"",
                         "stroke \"#475569\"", "shape Box"]),
        ("d4-person-external", ["background \"#FEF3C7\"", "color \"#78350F\"",
                                "stroke \"#B45309\"", "shape Person"]),
        ("d4-person-internal", ["background \"#DBEAFE\"", "color \"#1E3A8A\"",
                                "stroke \"#1D4ED8\"", "shape Person"]),
        ("d4-deprecated", ["background \"#F1F5F9\"", "color \"#64748B\"",
                           "stroke \"#94A3B8\"", "border dashed"]),
    ]
    for tag, properties in style_blocks:
        lines.append(f'      element "{tag}" {{')
        for prop in properties:
            lines.append(f"        {prop}")
        lines.append("      }")
    relationship_styles = [
        ("async", ["style dashed"]),
        ("cross_boundary", ["color \"#DC2626\"", "thickness 2"]),
        ("deprecated", ["color \"#94A3B8\"", "style dashed"]),
    ]
    for tag, properties in relationship_styles:
        lines.append(f'      relationship "{tag}" {{')
        for prop in properties:
            lines.append(f"        {prop}")
        lines.append("      }")
    lines.extend([
        "    }",
        "  }",
        "}",
    ])
    return "\n".join(lines) + "\n"


# ------------------------------------------------------ adapter markdown page


def md_cell(value: Any) -> str:
    return " ".join(str(value).split()).replace("|", "\\|")


def md_node_kind(entity: Dict[str, Any]) -> str:
    return {"SYS": "System", "CNT": "Container", "CMP": "Component",
            "EXT": "External", "PER": "Person"}.get(entity.get("kind", ""), "?")


def md_node_type(entity: Dict[str, Any]) -> str:
    kind = entity.get("kind")
    if kind == "SYS":
        return "—"
    if kind in ("EXT", "PER"):
        return entity.get("type", "—")
    tech = entity.get("tech_stack") or []
    base = entity.get("type", "")
    return f"{base}; {', '.join(tech)}" if tech else base


def md_node_status(entity: Dict[str, Any]) -> str:
    if entity.get("kind") not in ("CNT", "CMP"):
        return "—"
    return entity.get("status", "active")


def md_node_ref(entity: Dict[str, Any]) -> str:
    name = entity.get("name", "")
    return f"[{entity['id']}] {name}" if name else f"[{entity['id']}]"


def markdown_review_sections(nodes: List[Dict[str, Any]],
                             edges: List[Dict[str, Any]],
                             sys_node: Dict[str, Any], level: int,
                             focus: Optional[str]) -> List[str]:
    names = {n["id"]: n.get("name", "") for n in nodes}
    counts = Counter(n["kind"] for n in nodes)
    kind_order = [("SYS", "system"), ("CNT", "container"), ("CMP", "component"),
                  ("EXT", "external"), ("PER", "person")]
    count_text = ", ".join(f"{counts[k]} {label}{'' if counts[k] == 1 else 's'}"
                           for k, label in kind_order if counts[k])
    boundary = [e for e in edges if e["cross_boundary"]]

    if level == 1:
        scope = (f"This system-context view treats **{sys_node.get('name', '')}** as a "
                 "black box. It shows the external systems and people that interact "
                 "with it, with internal flows rolled up to system-level relationships.")
    elif level == 2:
        scope = (f"This container view shows the deployable/runtime units inside "
                 f"**{sys_node.get('name', '')}**, plus the external systems and people "
                 "they connect to. Component-level detail is intentionally hidden.")
    else:
        focus_name = names.get(focus, focus or "")
        scope = (f"This component view focuses on **{focus_name}**. It shows the "
                 "container's components, collapsed sibling containers, and direct "
                 "external/person dependencies.")

    lines = [
        "## Overview",
        "",
        scope,
        "",
        f"- **System:** "
        + (md_node_ref(sys_node) if level < 3 else md_cell(sys_node.get('name', ''))),
        f"- **View:** L{level} — "
        + {1: "System Context", 2: "Container View", 3: "Component View"}[level],
        f"- **Nodes:** {len(nodes)}" + (f" — {count_text}" if count_text else ""),
        f"- **Relationships:** {len(edges)}; **boundary crossings:** {len(boundary)}",
        "",
        "## Diagram",
        "",
    ]
    return lines


def markdown_node_sections(nodes: List[Dict[str, Any]],
                           edges: List[Dict[str, Any]]) -> List[str]:
    names = {n["id"]: n.get("name", "") for n in nodes}
    lines = [
        "## Nodes",
        "",
        "| ID | Name | Kind | Type / technology | Status | Standards |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for node in nodes:
        standards = ", ".join(node.get("standards") or []) or "—"
        lines.append(
            f"| `{md_cell('[' + node['id'] + ']')}` | {md_cell(node.get('name', ''))} "
            f"| {md_node_kind(node)} | {md_cell(md_node_type(node))} "
            f"| {md_node_status(node)} | {md_cell(standards)} |"
        )
    notes = [n for n in nodes if n.get("description") or n.get("owner")]
    if notes:
        lines.extend(["", "### Node notes", ""])
        for node in notes:
            bits = []
            if node.get("description"):
                bits.append(md_cell(node["description"]))
            if node.get("owner"):
                bits.append(f"Owner: {md_cell(node['owner'])}")
            lines.append(f"- **{md_node_ref(node)}** — " + " ".join(bits))
    lines.extend([
        "",
        "## Relationships",
        "",
        "| Relationship IDs | From | To | Action | Protocol | Sync | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    for edge in edges:
        rels = ", ".join(edge["rel_ids"])
        source = f"[{edge['source']}] {names.get(edge['source'], '')}".strip()
        target = f"[{edge['target']}] {names.get(edge['target'], '')}".strip()
        action = "; ".join(edge["labels"])
        protocol = "; ".join(edge["protocols"]) or "—"
        lines.append(
            f"| `[{md_cell(rels)}]` | {md_cell(source)} | {md_cell(target)} "
            f"| {md_cell(action)} | {md_cell(protocol)} "
            f"| {'sync' if edge['sync'] else 'async'} | {edge['status']} |"
        )
    crossings = [e for e in edges if e["cross_boundary"]]
    if crossings:
        lines.extend(["", "## Boundary crossings", "",
                      "These relationships cross the system boundary and require "
                      "security review.", ""])
        for edge in crossings:
            rels = ", ".join(edge["rel_ids"])
            lines.append(
                f"- **[{md_cell(rels)}]** {md_cell(edge['source'])} → "
                f"{md_cell(edge['target'])} — {md_cell('; '.join(edge['labels']))}"
            )
    return lines


def render_markdown(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]],
                    model: Dict[str, Any], level: int, focus: Optional[str],
                    arch_path: str, out_path: str) -> str:
    sys_node = model["system"]
    header = provenance_header(model, "markdown", level, focus)
    mermaid = render_mermaid(nodes, edges, model, level, focus)
    mermaid_body = mermaid.split("\n", 1)[1] if "\n" in mermaid else mermaid

    # Links are computed from the declared markdown output path so the artifact
    # remains byte-identical even when compiled to a temporary location.
    declared_md = next(
        (t for t in model["system"].get("render_targets", []) or []
         if t.get("format") == "markdown"
         and t.get("zoom_level") == level
         and (t.get("focus") == focus if level == 3 else not t.get("focus"))),
        None,
    )
    if declared_md and declared_md.get("output"):
        declared_out = os.path.join(
            os.path.dirname(os.path.abspath(arch_path)), declared_md["output"])
        out_dir = os.path.dirname(os.path.abspath(declared_out))
    else:
        out_dir = os.path.dirname(os.path.abspath(out_path))
    sidecar_link = os.path.relpath(os.path.abspath(arch_path), start=out_dir)
    raw_target = next(
        (t for t in model["system"].get("render_targets", []) or []
         if t.get("format") == "mermaid"
         and t.get("zoom_level") == level
         and (t.get("focus") == focus if level == 3 else not t.get("focus"))),
        None,
    )
    raw_link = ""
    if raw_target and raw_target.get("output"):
        raw_abs = os.path.join(os.path.dirname(os.path.abspath(arch_path)),
                               raw_target["output"])
        raw_link = os.path.relpath(raw_abs, start=out_dir)

    view_name = {1: "System Context", 2: "Container View", 3: "Component View"}[level]
    title_id = sys_node["id"] if level < 3 else focus
    title_name = sys_node.get("name", "")
    if level == 3:
        focus_node = next((n for n in nodes if n["id"] == focus), None)
        if focus_node:
            title_name = focus_node.get("name", "")
    title = f"[{title_id}] {title_name} — L{level} {view_name}"
    lines = [
        f"<!-- {header} -->",
        f"# {title}",
        "",
        f"**View:** L{level} {view_name} · **Focus:** "
        f"{('`' + focus + '`') if focus else '—'}",
        "",
        f"**Sidecar:** [`{os.path.basename(arch_path)}`]({sidecar_link})"
        + (f" · **Raw Mermaid:** [`{os.path.basename(raw_link)}`]({raw_link})"
           if raw_link else ""),
        "",
        "> Generated by D4. Do not edit this page; edit the sidecar and recompile.",
        "",
    ]
    lines.extend(markdown_review_sections(nodes, edges, sys_node, level, focus))
    lines.extend([
        "```mermaid",
        mermaid_body.rstrip("\n"),
        "```",
        "",
    ])
    lines.extend(markdown_node_sections(nodes, edges))
    return "\n".join(lines) + "\n"


# ------------------------------------------------ adapter architecture index


def render_architecture_index(model: Dict[str, Any], arch_path: str,
                              out_path: str) -> str:
    sys_node = model["system"]
    header = provenance_header(model, "architecture-index", 1, None)

    declared_index = next(
        (t for t in sys_node.get("render_targets", []) or []
         if t.get("format") == "architecture-index" and t.get("zoom_level") == 1),
        None,
    )
    if declared_index and declared_index.get("output"):
        declared_out = os.path.join(
            os.path.dirname(os.path.abspath(arch_path)), declared_index["output"])
        out_dir = os.path.dirname(os.path.abspath(declared_out))
    else:
        out_dir = os.path.dirname(os.path.abspath(out_path))

    sidecar_link = os.path.relpath(os.path.abspath(arch_path), start=out_dir)
    l1_nodes, l1_edges = render_view(model, 1, None)
    mermaid = render_mermaid(l1_nodes, l1_edges, model, 1, None)
    mermaid_body = mermaid.split("\n", 1)[1] if "\n" in mermaid else mermaid

    by_level: Dict[int, List[str]] = {1: [], 2: [], 3: []}
    view_names = {1: "System Context", 2: "Container View", 3: "Component View"}
    for target in sys_node.get("render_targets", []) or []:
        if target.get("format") == "architecture-index":
            continue
        level = target.get("zoom_level")
        output = target.get("output")
        if level not in by_level or not output:
            continue
        target_abs = os.path.join(os.path.dirname(os.path.abspath(arch_path)), output)
        link = os.path.relpath(target_abs, start=out_dir)
        by_level[level].append(
            f"- [{view_names[level]} — {target.get('format')}]({link})"
        )

    lines = [
        f"<!-- {header} -->",
        f"# [{sys_node['id']}] {sys_node.get('name', '')} — Architecture",
        "",
        f"**Sidecar:** [`{os.path.basename(arch_path)}`]({sidecar_link})",
        "",
        "> Generated by D4. Do not edit this page; edit the sidecar and recompile.",
        "",
        "## System Context",
        "",
        "```mermaid",
        mermaid_body.rstrip("\n"),
        "```",
        "",
        "## Detailed views",
        "",
    ]
    for level in (1, 2, 3):
        if by_level[level]:
            lines.append(f"### L{level} — {view_names[level]}")
            lines.extend(sorted(by_level[level]))
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------- tickets


def render_tickets(model: Dict[str, Any]) -> str:
    lines: List[str] = ["# D4 Work Breakdown", ""]
    for item in ticket_items(model):
        lines.append(f"## {item['ticket_id']} — {item['title']}")
        lines.append(f"**Ticket ID:** `{item['ticket_id']}`")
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
        lines.append(f"- [ ] Replace `{item['ticket_id']}` with the tracker ticket ID in `plan_refs` when filed.")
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
    if args.target == "architecture-index" and args.level != 1:
        diag = Diag(DIAG_CODES["target"], "error",
                    "architecture-index requires level 1")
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
    elif args.target == "plantuml":
        content = render_plantuml(nodes, edges, model, args.level, args.focus)
    elif args.target == "structurizr":
        content = render_structurizr(nodes, edges, model, args.level, args.focus)
    elif args.target == "markdown":
        content = render_markdown(nodes, edges, model, args.level, args.focus,
                                  args.arch, args.out)
    else:
        content = render_architecture_index(model, args.arch, args.out)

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
