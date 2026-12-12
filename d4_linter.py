#!/usr/bin/env python3
"""D4 Traceability & Drift Linter — v1.1.0.

Implements docs/linter.md and
specification.md §5: validates sidecar models against the JSON Schema,
enforces the status/annotation matrix, checks diagram artifacts in both
directions, verifies content-hash provenance (model-sha256 is authoritative),
and audits cross-boundary changes.

Diagnostic codes beyond the contract tables (which are silent about diagram
and boundary findings) are recorded in linter.md §5a and DEC-D4-015:

- D4-L008 unfilled {{placeholder}} values in a scaffold (error)
- D4-L009 duplicate declaration in a Structurizr DSL artifact (error)
- D4-L044 broken local link in a Markdown artifact (error)
- D4-L045 architecture index missing a declared target (error)
- D4-L046 container/component with no incident relationships (warning)
- D4-L047 duplicate node ID occurrence in an artifact (error)
- D4-L050 Draw.io edge endpoint references a missing cell (error)
- D4-L051 Draw.io cell has a missing parent (error)
- D4-L052 duplicate Draw.io cell ID (error)
- D4-L030 changed cross-boundary flow without security label (error)
- D4-L031 changed cross-boundary flow reported for review (advisory)
- D4-L032 boundary-audit input failure (bad --base-ref / --changed-files)
- D4-L040 expected node missing from artifact
- D4-L041 expected relationship missing from artifact
- D4-L042 unexpected node in artifact for this view
- D4-L043 unexpected relationship in artifact for this view

Exit codes: 0 pass, 1 lint failure, 2 usage/configuration error.

Boundary-audit CI metadata: the security label is read from the
D4_PR_LABELS (or PR_LABELS) environment variable, comma-separated.
"""

from __future__ import annotations

import argparse
import glob as globmod
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Set, Tuple

VERSION = "1.1.0"
REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO_ROOT, "tools"))

from d4_model import (  # noqa: E402
    DIAG_CODES,
    ID_PATTERNS,
    SUPPORTED_TARGETS,
    Diag,
    ModelError,
    apply_defaults,
    check_schema_version,
    collect_entities,
    load_sidecar_file,
    load_sidecar_text,
    placeholder_count,
    model_sha256,
    render_view,
    sidecar_sha256,
    validate_model,
    validate_schema,
)
from d4_config import (  # noqa: E402
    DEFAULT_DOCS_DIR,
    ConfigError,
    discover_config,
    load_config,
    resolve_output_path,
    resolve_roots,
)
from d4_registry import (  # noqa: E402
    RegistryError,
    discover_registry,
    load_registry,
)
from d4_theme import (  # noqa: E402
    ThemeError,
    is_default_theme,
    load_resolved_theme,
    theme_name,
    theme_sha256,
)

DEFAULT_SCHEMA = "schema/d4-arch.schema.json"

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "__pycache__"}

NODE_ANN_RE = re.compile(r"@arch-id:\s*([A-Za-z0-9.\-]+)")
REL_ANN_RE = re.compile(r"@arch-rel:\s*([A-Za-z0-9\-]+)")
IAC_NODE_RE = re.compile(r"\b(?:ArchID|arch_id)\s*=\s*\"([A-Za-z0-9.\-]+)\"")

NODE_ID_RE = re.compile(r"\[((?:SYS|EXT|PER)-[A-Za-z0-9.\-]+)\]")
REL_ID_RE = re.compile(r"\[(REL-[A-Za-z0-9\-]+(?:\s*,\s*REL-[A-Za-z0-9\-]+)*)\]")
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")

DSL_DECL_RE = re.compile(
    r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*"
    r"(?:softwareSystem|person|container|component|element)\b",
    re.MULTILINE)

HEADER_RE = re.compile(
    r"d4-generated:\s*model-sha256=([0-9a-f]{64})\s+sidecar-sha256=([0-9a-f]{64})\s+"
    r"(?:theme-name=(\S+)\s+theme-sha256=([0-9a-f]{64})\s+)?"
    r"schema_version=([0-9.]+)\s+level=([123])\s+focus=(\S+)\s+"
    r"target=(mermaid|drawio|plantuml|structurizr|markdown|architecture-index)\s+generator=d4-compiler/(\S+)")

DOC_EXT = {".md", ".mdx", ".rst", ".txt", ".adoc", ".asciidoc"}

BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".gz",
              ".tgz", ".whl", ".so", ".dylib", ".dll", ".exe", ".bin", ".class",
              ".jar", ".woff", ".woff2", ".ttf", ".otf", ".mp3", ".mp4", ".db",
              ".sqlite", ".pem", ".key"}

LINT_CODES = {
    "endpoint": "D4-L004",
    "status": "D4-L005",
    "focus": "D4-L006",
    "target": "D4-L007",
}


def diag(code: str, severity: str, message: str, path: str = "",
         id: Optional[str] = None) -> Dict[str, Any]:
    out = {"code": code, "severity": severity, "message": message}
    if path:
        out["path"] = path
    if id is not None:
        out["id"] = id
    return out


# ------------------------------------------------------------- sidecar load


def resolve_arch_args(arch_args: List[str]) -> List[str]:
    paths: List[str] = []
    for arg in arch_args:
        if any(ch in arg for ch in "*?["):
            paths.extend(sorted(globmod.glob(arg, recursive=True)))
        else:
            paths.append(arg)
    seen: Set[str] = set()
    unique: List[str] = []
    for p in paths:
        norm = os.path.normpath(p)
        if norm not in seen:
            seen.add(norm)
            unique.append(norm)
    return unique


def load_sidecars(paths: List[str]) -> Tuple[List[Tuple[str, Dict[str, Any]]],
                                             List[Dict[str, Any]]]:
    """Load sidecars; returns ([(path, model)], diagnostics)."""
    loaded: List[Tuple[str, Dict[str, Any]]] = []
    diags: List[Dict[str, Any]] = []
    for path in paths:
        try:
            model = load_sidecar_file(path)
        except ModelError as exc:
            d = exc.diag.to_dict()
            d["code"] = DIAG_CODES["lint_parse"]
            diags.append(d)
            continue
        loaded.append((path, model))
    return loaded, diags


# --------------------------------------------------------- annotation scan


def walk_files(roots: List[str]) -> List[str]:
    files: List[str] = []
    for root in roots:
        if os.path.isfile(root):
            files.append(root)
            continue
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                files.append(os.path.join(dirpath, name))
    return files


def read_text(path: str) -> Optional[str]:
    if os.path.splitext(path)[1].lower() in BINARY_EXT:
        return None
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def is_documentation(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in DOC_EXT


def scan_annotations(src_roots: List[str], iac_roots: List[str]) -> Dict[str, str]:
    """Node ID -> first source path annotated via @arch-id or IaC tags."""
    found: Dict[str, str] = {}
    iac_paths = set(walk_files(iac_roots))
    for path in walk_files(src_roots) + walk_files(iac_roots):
        if is_documentation(path):
            continue
        text = read_text(path)
        if text is None:
            continue
        for eid in NODE_ANN_RE.findall(text):
            found.setdefault(eid, path)
        if path in iac_paths:
            for eid in IAC_NODE_RE.findall(text):
                found.setdefault(eid, path)
    return found


def scan_rel_annotations(src_roots: List[str], test_roots: List[str],
                        declared_rels: Set[str]) -> Dict[str, str]:
    """Relationship ID -> first source path annotated via @arch-rel or tests."""
    found: Dict[str, str] = {}
    for path in walk_files(src_roots):
        if is_documentation(path):
            continue
        text = read_text(path)
        if text is None:
            continue
        for rel_id in REL_ANN_RE.findall(text):
            found.setdefault(rel_id, path)
    if test_roots:
        blobs = [(p, read_text(p)) for p in walk_files(test_roots)
                 if not is_documentation(p)]
        for rel_id in declared_rels:
            prefix = test_name_prefix(rel_id)
            for path, text in blobs:
                if text is not None and prefix in text:
                    found.setdefault(rel_id, path)
                    break
    return found


def test_name_prefix(rel_id: str) -> str:
    """REL-API-STRIPE-01 -> Test_REL_API_STRIPE_01 (hyphens to underscores)."""
    return "Test_" + rel_id.replace("-", "_")


# --------------------------------------------------------- diagram parsing


def artifact_text(path: str) -> str:
    if os.path.splitext(path)[1].lower() == ".drawio":
        # ID extraction reads mxCell values/labels only — the <diagram> element's
        # bracketed name (contract §7.1) must not leak node IDs into the check.
        tree = ET.parse(path)
        parts: List[str] = []
        for elem in tree.iter("mxCell"):
            if elem.get("value"):
                parts.append(elem.get("value"))
            if elem.text:
                parts.append(elem.text)
        return " ".join(parts)
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def raw_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def duplicate_dsl_declarations(text: str) -> List[str]:
    """Identifiers assigned more than once in a Structurizr DSL model block."""
    seen: Set[str] = set()
    duplicates: List[str] = []
    for match in DSL_DECL_RE.finditer(text):
        identifier = match.group(1)
        if identifier in seen and identifier not in duplicates:
            duplicates.append(identifier)
        seen.add(identifier)
    return sorted(duplicates)


def extract_ids(text: str) -> Tuple[Set[str], Set[str]]:
    nodes: Set[str] = set()
    for match in NODE_ID_RE.findall(text):
        for kind, pattern in ID_PATTERNS.items():
            if kind != "REL" and pattern.match(match):
                nodes.add(match)
                break
    rels: Set[str] = set()
    for group in REL_ID_RE.findall(text):
        for part in group.split(","):
            part = part.strip()
            if ID_PATTERNS["REL"].match(part):
                rels.add(part)
    return nodes, rels


# -------------------------------------------------------------------- main


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="d4_linter.py",
        description=f"D4 Traceability & Drift Linter v{VERSION} (CI gate)")
    parser.add_argument("--arch", action="append", required=True,
                        help="sidecar path or glob (repeatable)")
    parser.add_argument("--src", action="append", default=[],
                        help="source root for @arch-id/@arch-rel (repeatable)")
    parser.add_argument("--tests", action="append", default=[],
                        help="test root for Test_REL_* names (repeatable)")
    parser.add_argument("--iac", action="append", default=[],
                        help="IaC root for ArchID=/arch_id= tags (repeatable)")
    parser.add_argument("--schema", default=None,
                        help="JSON Schema path (default: schema/d4-arch.schema.json "
                             "relative to the repository root)")
    parser.add_argument("--base-ref", default=None,
                        help="git ref for the boundary audit diff")
    parser.add_argument("--changed-files", default=None,
                        help="file with one changed path per line (boundary audit)")
    parser.add_argument("--fail-on-boundary", action="store_true",
                        help="fail when a cross-boundary flow changed without approval")
    parser.add_argument("--security-label", default="security-reviewed",
                        help="PR label that satisfies the boundary gate")
    parser.add_argument("--strict-tickets", action="store_true",
                        help="fail on active entities with empty plan_refs")
    parser.add_argument("--strict-drift", action="store_true",
                        help="fail on sidecar-sha256 mismatch as well")
    parser.add_argument("--config", default=None,
                        help="path to d4.config.yaml for default roots")
    parser.add_argument("--no-config", action="store_true",
                        help="ignore an auto-discovered d4.config.yaml")
    parser.add_argument("--theme", default=None,
                        help="path to a d4.theme.yaml; overrides the config theme")
    parser.add_argument("--registry", default=None,
                        help="path to d4.registry.yaml for cross-sidecar checks")
    parser.add_argument("--no-registry", action="store_true",
                        help="ignore an auto-discovered d4.registry.yaml")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.base_ref and args.changed_files:
        print("error: --base-ref and --changed-files are mutually exclusive",
              file=sys.stderr)
        return 2

    diagnostics: List[Dict[str, Any]] = []

    def add(code: str, severity: str, message: str, path: str = "",
            id: Optional[str] = None) -> None:
        diagnostics.append(diag(code, severity, message, path, id))

    def fatal_exit(fail: bool = True) -> int:
        return finish(diagnostics, [p for p, _ in sidecars], args, fail)

    # 1. load sidecars
    arch_paths = resolve_arch_args(args.arch)
    if not arch_paths:
        print("error: --arch matched no sidecar files", file=sys.stderr)
        return 2

    if args.config and args.no_config:
        print("error: --config and --no-config are mutually exclusive",
              file=sys.stderr)
        return 2
    config_path = args.config
    if config_path is None and not args.no_config:
        try:
            config_path = discover_config(arch_paths)
        except ConfigError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    try:
        config = load_config(config_path) if config_path else None
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if config is not None:
        args.src = resolve_roots(args.src, config, "src", arch_paths)
        args.tests = resolve_roots(args.tests, config, "tests", arch_paths)
        args.iac = resolve_roots(args.iac, config, "iac", arch_paths)

    try:
        theme = load_resolved_theme(config.theme if config else None, args.theme)
    except ThemeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    docs_dir = config.docs_dir if config is not None else DEFAULT_DOCS_DIR
    project_root = os.path.dirname(config.path) if config is not None else None

    if args.registry and args.no_registry:
        print("error: --registry and --no-registry are mutually exclusive",
              file=sys.stderr)
        return 2
    registry = None
    registry_path = args.registry
    if registry_path is None and not args.no_registry:
        try:
            registry_path = discover_registry(arch_paths)
        except RegistryError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    if registry_path:
        try:
            registry = load_registry(registry_path)
        except RegistryError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        seen_paths = {os.path.normpath(path) for path in arch_paths}
        for entry in registry.systems.values():
            normalized = os.path.normpath(str(entry.sidecar))
            if normalized not in seen_paths:
                arch_paths.append(normalized)
                seen_paths.add(normalized)

    sidecars, load_diags = load_sidecars(arch_paths)
    diagnostics.extend(load_diags)
    if load_diags:
        return fatal_exit()

    registry_entities: Optional[Dict[str, Dict[str, Any]]] = None
    if registry is not None:
        loaded_by_path = {
            os.path.normpath(str(path)): model for path, model in sidecars
        }
        registry_entities = {}
        for entry in registry.systems.values():
            normalized = os.path.normpath(str(entry.sidecar))
            model = loaded_by_path.get(normalized)
            if model is None:
                continue
            actual = model.get("system", {}).get("id")
            if actual != entry.system_id:
                add("D4-L048", "error",
                    f"registry entry {entry.system_id!r} points at {normalized}, "
                    f"but that sidecar declares {actual!r}", normalized,
                    entry.system_id)
                continue
            registry_entities[entry.system_id] = collect_entities(model)
        if any(d["severity"] == "error" for d in diagnostics):
            return fatal_exit()

    # 2. friendly placeholder pre-check — stop before cascading schema errors
    for path, model in sidecars:
        placeholders = placeholder_count(model)
        if placeholders:
            add(DIAG_CODES["lint_placeholder"], "error",
                f"{path} still contains {placeholders} template placeholder(s); "
                "replace {{...}} values before validation", path)
    if any(d["severity"] == "error" for d in diagnostics):
        return fatal_exit()

    # 3. schema validation + schema_version policy
    schema_path = args.schema or DEFAULT_SCHEMA
    if not os.path.isabs(schema_path):
        candidate = os.path.join(REPO_ROOT, schema_path)
        if os.path.exists(candidate):
            schema_path = candidate
    if not os.path.exists(schema_path):
        print(f"error: JSON Schema not found at {schema_path}", file=sys.stderr)
        return 2
    for path, model in sidecars:
        try:
            schema_diags = validate_schema(model, schema_path, path,
                                           code=DIAG_CODES["lint_schema"])
        except ModelError as exc:
            print(f"error: {exc.diag.message}", file=sys.stderr)
            return 2
        for d in schema_diags:
            add(d.code, d.severity, d.message, d.path)
        for d in check_schema_version(model, path):
            add(DIAG_CODES["lint_schema_version"], d.severity, d.message, path)
    if any(d["severity"] == "error" for d in diagnostics):
        return fatal_exit()

    # 4. global ID registry — nodes are global; relationships are namespaced by
    # their system id in v1.1.
    id_registry: Dict[str, Tuple[str, str]] = {}
    duplicate = False
    for path, model in sidecars:
        system_id = model.get("system", {}).get("id", "")
        for eid, kind in collect_ids(model):
            key = f"{system_id}/{eid}" if kind == "REL" else eid
            if key in id_registry and id_registry[key][0] != path:
                add(DIAG_CODES["lint_dup"], "error",
                    f"{kind} id {key!r} is declared in both "
                    f"{id_registry[key][0]} and {path}", path, eid)
                duplicate = True
            else:
                id_registry[key] = (path, kind)
    if duplicate:
        return fatal_exit()

    # 5. structural warning: nodes with no incident relationships
    for path, model in sidecars:
        sys_model = model.get("system", {})
        touched: Set[str] = set()
        for rel in sys_model.get("relationships", []) or []:
            touched.add(rel.get("source", ""))
            touched.add(rel.get("target", ""))
        for cnt in sys_model.get("containers", []) or []:
            components = cnt.get("components", []) or []
            container_touched = cnt["id"] in touched
            component_touched = any(c["id"] in touched for c in components)
            if not container_touched and not component_touched:
                add(DIAG_CODES["lint_isolated"], "warning",
                    f"container {cnt['id']} has no incident relationships "
                    "and no wired components", path, cnt["id"])
            for cmp_ in components:
                if cmp_["id"] not in touched:
                    add(DIAG_CODES["lint_isolated"], "warning",
                        f"component {cmp_['id']} has no incident relationships",
                        path, cmp_["id"])

    # 6. per-sidecar model checks with defaults applied
    for path, model in sidecars:
        apply_defaults(model)
        for d in validate_model(model, path, codes=LINT_CODES,
                                registry_entities=registry_entities):
            add(d.code, d.severity, d.message, d.path, d.id)
    if any(d["severity"] == "error" for d in diagnostics):
        return fatal_exit()

    # 7. scan annotations
    declared_nodes: Set[str] = set()
    declared_rels: Set[str] = set()
    rel_owners: Dict[str, Set[str]] = {}
    for _, model in sidecars:
        system_id = model.get("system", {}).get("id", "")
        for eid, kind in collect_ids(model):
            if kind != "REL":
                declared_nodes.add(eid)
        for rel in model.get("system", {}).get("relationships", []) or []:
            declared_rels.add(rel["id"])
            rel_owners.setdefault(rel["id"], set()).add(system_id)
    for rel_id, owners in sorted(rel_owners.items()):
        if len(owners) > 1:
            add("D4-L049", "warning",
                f"relationship id {rel_id!r} is used by multiple systems "
                f"({', '.join(sorted(owners))}); use a qualified annotation",
                "", rel_id)

    annotated_nodes = scan_annotations(args.src, args.iac)
    annotated_rels = scan_rel_annotations(args.src, args.tests, declared_rels)

    # 8. orphan/ghost and status checks
    for path, model in sidecars:
        sys_model = model.get("system", {})
        for cnt in sys_model.get("containers", []) or []:
            orphan_check(cnt, path, annotated_nodes, annotated_rels, add,
                         args, test_roots=args.tests)
            for cmp_ in cnt.get("components", []) or []:
                orphan_check(cmp_, path, annotated_nodes, annotated_rels, add,
                             args, test_roots=args.tests)
        for rel in sys_model.get("relationships", []) or []:
            orphan_check(rel, path, annotated_nodes, annotated_rels, add,
                         args, test_roots=args.tests)

    for annotated_id in sorted(annotated_nodes):
        if annotated_id in declared_nodes:
            continue
        # EXT-*/PER-* are known IDs; a SYS-* root is allowed but not required.
        # Any other SYS-prefixed id (containers/components) is a ghost.
        if annotated_id.startswith(("EXT-", "PER-")):
            continue
        if annotated_id.startswith("SYS-") and "." not in annotated_id:
            continue
        add(DIAG_CODES["lint_ghost_node"], "error",
            f"@arch-id {annotated_id!r} is not declared in any sidecar",
            annotated_nodes.get(annotated_id, id_registry.get(annotated_id, ("",))[0]),
            annotated_id)
    for annotated_id in sorted(annotated_rels):
        if annotated_id not in declared_rels:
            add(DIAG_CODES["lint_ghost_rel"], "error",
                f"@arch-rel {annotated_id!r} is not declared in any sidecar", "",
                annotated_id)

    # 9-10. diagram validation + provenance drift per declared render target
    for path, model in sidecars:
        for target in model.get("system", {}).get("render_targets", []) or []:
            validate_target(model, target, path, add, args, theme,
                            docs_dir, project_root)

    # 11. boundary audit
    boundary_audit(sidecars, args, add)

    # mtime fallback warnings (content hash is authoritative)
    for path, model in sidecars:
        try:
            arch_mtime = os.path.getmtime(path)
        except OSError:
            continue
        for target in model.get("system", {}).get("render_targets", []) or []:
            out = target.get("output", "")
            artifact = resolve_output(path, out, docs_dir, project_root) if out else ""
            if artifact and os.path.exists(artifact) and os.path.getmtime(artifact) < arch_mtime:
                add(DIAG_CODES["lint_mtime"], "warning",
                    f"{out} is older than {path} (mtime fallback warning only; "
                    "the content hash is authoritative)", path)

    return finish(diagnostics, [p for p, _ in sidecars], args, 1)


def collect_ids(model: Dict[str, Any]) -> List[Tuple[str, str]]:
    sys_model = model.get("system", {})
    out: List[Tuple[str, str]] = [(sys_model.get("id", ""), "SYS")]
    for cnt in sys_model.get("containers", []) or []:
        out.append((cnt["id"], "CNT"))
        for cmp_ in cnt.get("components", []) or []:
            out.append((cmp_["id"], "CMP"))
    for ext in sys_model.get("externals", []) or []:
        out.append((ext["id"], "EXT"))
    for per in sys_model.get("persons", []) or []:
        out.append((per["id"], "PER"))
    for rel in sys_model.get("relationships", []) or []:
        out.append((rel["id"], "REL"))
    return out


def orphan_check(entity: Dict[str, Any], path: str, annotated_nodes: Set[str],
                 annotated_rels: Set[str], add, args,
                 test_roots: Optional[List[str]] = None) -> None:
    eid = entity["id"]
    status = entity.get("status", "active")
    is_rel = eid.startswith("REL-")
    if status != "active":
        return  # planned/deprecated are exempt (§6.1)
    if is_rel:
        if eid not in annotated_rels:
            add(DIAG_CODES["lint_orphan_rel"], "error",
                f"active relationship {eid} has no @arch-rel annotation and no "
                "Test_REL_* test", path, eid)
    else:
        if eid not in annotated_nodes:
            add(DIAG_CODES["lint_orphan_node"], "error",
                f"active container/component {eid} has no @arch-id annotation or "
                "ArchID IaC tag", path, eid)
    if not entity.get("plan_refs"):
        add(DIAG_CODES["lint_ticket"], "warning",
            f"active entity {eid} has empty plan_refs (advisory; "
            "use --strict-tickets to fail)", path, eid)


def resolve_output(sidecar_path: str, out: str,
                   docs_dir: str = DEFAULT_DOCS_DIR,
                   project_root: Optional[str] = None) -> str:
    """Resolve a render-target output, including the v1.1 `{docs}` token."""
    if os.path.isabs(out):
        return out
    return resolve_output_path(sidecar_path, out, docs_dir, project_root)


def check_drawio_structure(artifact_path: str, out_path: str, path: str,
                           add) -> None:
    """Validate Draw.io cell references that label-based checks cannot see."""
    try:
        tree = ET.parse(artifact_path)
    except (OSError, ET.ParseError) as exc:
        add("D4-L050", "error",
            f"{out_path}: cannot parse Draw.io XML: {exc}", artifact_path)
        return

    ids: Dict[str, int] = {}
    for element in tree.iter():
        cell_id = element.get("id")
        if cell_id is not None:
            ids[cell_id] = ids.get(cell_id, 0) + 1
    for cell_id, count in sorted(ids.items()):
        if count > 1:
            add("D4-L052", "error",
                f"{out_path}: Draw.io cell id {cell_id!r} appears {count} times",
                artifact_path, cell_id)

    for element in tree.iter("mxCell"):
        cell_id = element.get("id")
        parent = element.get("parent")
        if parent and parent not in ids:
            add("D4-L051", "error",
                f"{out_path}: Draw.io cell {cell_id!r} has missing parent "
                f"{parent!r}", artifact_path, cell_id)
        if element.get("edge") == "1":
            for field in ("source", "target"):
                endpoint = element.get(field)
                if endpoint and endpoint not in ids:
                    add("D4-L050", "error",
                        f"{out_path}: Draw.io edge {cell_id!r} {field} "
                        f"{endpoint!r} does not exist", artifact_path, cell_id)


def validate_target(model: Dict[str, Any], target: Dict[str, Any], path: str,
                    add, args, theme: Dict[str, Any],
                    docs_dir: str = DEFAULT_DOCS_DIR,
                    project_root: Optional[str] = None) -> None:
    out_path = target.get("output", "")
    fmt = target.get("format", "")
    level = target.get("zoom_level")
    focus = target.get("focus")
    if fmt not in SUPPORTED_TARGETS:
        add(DIAG_CODES["lint_target"], "error",
            f"render target {out_path!r}: unsupported format {fmt!r}", path)
        return
    artifact_path = resolve_output(path, out_path, docs_dir, project_root)
    if not out_path or not os.path.exists(artifact_path):
        add(DIAG_CODES["lint_header"], "error",
            f"declared artifact missing: {out_path}", path)
        return

    try:
        nodes, edges = render_view(model, level, focus)
    except ModelError as exc:
        add(DIAG_CODES["lint_focus"], "error", exc.diag.message, path)
        return
    expected_nodes = {n["id"] for n in nodes}
    expected_rels: Set[str] = set()
    for edge in edges:
        expected_rels.update(edge["rel_ids"])

    try:
        text = artifact_text(artifact_path)
    except (OSError, ET.ParseError) as exc:
        add(DIAG_CODES["lint_header"], "error", f"cannot parse {out_path}: {exc}", path)
        return
    header = HEADER_RE.search(raw_text(artifact_path))
    if header is None:
        add(DIAG_CODES["lint_header"], "error",
            f"missing or malformed provenance header in {out_path}", path)
        return
    check_header(header, model, level, focus, fmt, out_path, path, add, args, theme)

    if fmt == "drawio":
        check_drawio_structure(artifact_path, out_path, path, add)

    if fmt == "structurizr":
        for identifier in duplicate_dsl_declarations(text):
            add(DIAG_CODES["lint_dsl_dup"], "error",
                f"{out_path}: duplicate Structurizr identifier {identifier!r}",
                artifact_path, identifier)

    if fmt in ("markdown", "architecture-index"):
        link_targets = set()
        for raw_link in MARKDOWN_LINK_RE.findall(text):
            target = raw_link.strip()
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            target_path = target.split("#", 1)[0].strip("<>")
            if not target_path:
                continue
            link_targets.add(target_path)
            resolved = os.path.normpath(os.path.join(
                os.path.dirname(os.path.abspath(artifact_path)), target_path))
            if not os.path.exists(resolved):
                add(DIAG_CODES["lint_broken_link"], "error",
                    f"{out_path}: broken local link {target!r}", artifact_path)
        if fmt == "architecture-index":
            artifact_dir = os.path.dirname(os.path.abspath(artifact_path))
            for other in model["system"].get("render_targets", []) or []:
                if other.get("format") == "architecture-index" or not other.get("output"):
                    continue
                other_abs = resolve_output(
                    path, other["output"], docs_dir, project_root
                )
                relative = os.path.relpath(other_abs, start=artifact_dir)
                if relative not in link_targets:
                    add(DIAG_CODES["lint_index_missing"], "error",
                        f"{out_path}: architecture index does not link to {other['output']}",
                        artifact_path)

    if fmt not in ("markdown", "architecture-index"):
        occurrences: Dict[str, int] = {}
        for node_id in NODE_ID_RE.findall(text):
            occurrences[node_id] = occurrences.get(node_id, 0) + 1
        for node_id, count in sorted(occurrences.items()):
            if count > 1:
                add(DIAG_CODES["lint_duplicate_in_artifact"], "error",
                    f"{out_path}: node ID {node_id} appears {count} times",
                    artifact_path, node_id)

    found_nodes, found_rels = extract_ids(text)
    for missing in sorted(expected_nodes - found_nodes):
        add("D4-L040", "error",
            f"{out_path}: expected node {missing} is not rendered", path, missing)
    for missing in sorted(expected_rels - found_rels):
        add("D4-L041", "error",
            f"{out_path}: expected relationship {missing} is not rendered", path, missing)
    for extra in sorted(found_nodes - expected_nodes):
        add("D4-L042", "error",
            f"{out_path}: unexpected node {extra} for this view", path, extra)
    for extra in sorted(found_rels - expected_rels):
        add("D4-L043", "error",
            f"{out_path}: unexpected relationship {extra} for this view", path, extra)


def check_header(header: "re.Match[str]", model: Dict[str, Any], level: int,
                 focus: Optional[str], fmt: str, out_path: str, path: str,
                 add, args, theme: Dict[str, Any]) -> None:
    (model_hash, sidecar_hash, hdr_theme_name, hdr_theme_hash,
     schema_version, hdr_level, hdr_focus, hdr_target, _) = header.groups()
    if is_default_theme(theme):
        if hdr_theme_name is not None:
            add("D4-L053", "error",
                f"{out_path}: compiled with theme {hdr_theme_name!r}; pass the "
                "same theme/config to verify it", path)
    else:
        want_name = theme_name(theme)
        want_hash = theme_sha256(theme)
        if hdr_theme_name is None:
            add("D4-L053", "error",
                f"{out_path}: missing theme provenance for configured theme "
                f"{want_name!r} (recompile)", path)
        elif (hdr_theme_name, hdr_theme_hash) != (want_name, want_hash):
            add("D4-L053", "error",
                f"{out_path}: theme {hdr_theme_name!r} does not match configured "
                f"theme {want_name!r} (recompile)", path)
    want_focus = focus if (level == 3 and focus) else "-"
    if hdr_focus != want_focus:
        add(DIAG_CODES["lint_header"], "error",
            f"{out_path}: header focus {hdr_focus!r} does not match declared "
            f"focus {want_focus!r}", path)
    if hdr_target != fmt:
        add(DIAG_CODES["lint_header"], "error",
            f"{out_path}: header target {hdr_target!r} does not match declared "
            f"format {fmt!r}", path)
    if hdr_level != str(level):
        add(DIAG_CODES["lint_header"], "error",
            f"{out_path}: header level {hdr_level} does not match declared "
            f"zoom_level {level}", path)
    if schema_version != model.get("schema_version", ""):
        add(DIAG_CODES["lint_schema_version"], "error",
            f"{out_path}: header schema_version {schema_version} != sidecar "
            f"{model.get('schema_version', '')}", path)
    expected = model_sha256(model, fmt, level, focus if level == 3 else None)
    if model_hash != expected:
        add(DIAG_CODES["lint_drift"], "error",
            f"{out_path} is stale: header model-sha256 {model_hash[:12]}… != "
            f"recomputed {expected[:12]}… (re-compile)", path)
    want_sidecar = sidecar_sha256(model)
    if sidecar_hash != want_sidecar:
        severity = "error" if args.strict_drift else "warning"
        add(DIAG_CODES["lint_sidecar_hash"], severity,
            f"{out_path}: header sidecar-sha256 mismatch (informational per "
            "spec §4.6)", path)


def changed_paths_from_git(base_ref: str, cwd: str) -> Optional[List[str]]:
    try:
        result = subprocess.run(
            ["git", "diff", "--name-only", base_ref],
            capture_output=True, text=True, check=True, cwd=cwd)
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]
    except (subprocess.CalledProcessError, OSError):
        return None


def changed_paths_from_list(path: str) -> Optional[List[str]]:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return [line.strip() for line in fh.read().splitlines() if line.strip()]
    except OSError:
        return None


def diff_changed_rel_ids(base_ref: str, sidecar_path: str, cwd: str) -> Optional[Set[str]]:
    """REL IDs whose lines changed in `git diff <base-ref> -- <sidecar>`."""
    try:
        result = subprocess.run(
            ["git", "diff", "--unified=0", base_ref, "--", sidecar_path],
            capture_output=True, text=True, check=True, cwd=cwd)
    except (subprocess.CalledProcessError, OSError):
        return None
    changed: Set[str] = set()
    for line in result.stdout.splitlines():
        if line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
            for match in re.findall(r"REL-[A-Z0-9\-]+-[0-9]{2}", line):
                changed.add(match)
    return changed


def boundary_audit(sidecars: List[Tuple[str, Dict[str, Any]]], args, add) -> None:
    """Spec §5.7: report/fail changed cross-boundary flows.

    A flow counts as changed when its sidecar changed in the diff and — when a
    base ref is available — its id appears in a changed hunk. With only a
    changed-file list, every declared cross-boundary flow of a changed sidecar
    is reported.
    """
    flows: List[Tuple[str, Dict[str, Any]]] = []
    for path, model in sidecars:
        for rel in model.get("system", {}).get("relationships", []) or []:
            def kind(endpoint: str) -> str:
                for name, pattern in ID_PATTERNS.items():
                    if name != "REL" and pattern.match(endpoint):
                        return name
                return "?"
            kinds = {kind(rel["source"]), kind(rel["target"])}
            if "EXT" in kinds and ("CNT" in kinds or "CMP" in kinds) and len(kinds) == 2:
                flows.append((path, rel))

    if not flows:
        return

    changed_paths: Optional[List[str]] = None
    git_cwd = os.path.dirname(os.path.abspath(sidecars[0][0])) if sidecars else None
    if args.base_ref:
        changed_paths = changed_paths_from_git(args.base_ref, git_cwd)
        if changed_paths is None:
            add("D4-L032", "error",
                f"cannot compute git diff against {args.base_ref!r}", "")
            return
    elif args.changed_files:
        changed_paths = changed_paths_from_list(args.changed_files)
        if changed_paths is None:
            add("D4-L032", "error",
                f"cannot read changed-files list {args.changed_files!r}", "")
            return

    labels_env = os.environ.get("D4_PR_LABELS", "") or os.environ.get("PR_LABELS", "")
    labels = {part.strip() for part in labels_env.split(",") if part.strip()}
    approved = args.security_label in labels

    for sidecar_path, rel in flows:
        if changed_paths is not None:
            changed_resolved = {
                os.path.normpath(os.path.join(git_cwd, p)) if not os.path.isabs(p) else
                os.path.normpath(p)
                for p in changed_paths}
            if os.path.abspath(sidecar_path) not in changed_resolved:
                continue
        if changed_paths is not None and args.base_ref:
            changed_rel_ids = diff_changed_rel_ids(args.base_ref, sidecar_path, git_cwd)
            if changed_rel_ids is not None and rel["id"] not in changed_rel_ids:
                continue
        classification = rel.get("data_classification", "unclassified")
        resilience = rel.get("resilience", "none declared")
        message = (f"cross-boundary flow {rel['id']} ({rel['source']} → "
                   f"{rel['target']}) changed: classification={classification}, "
                   f"resilience={resilience}")
        if args.fail_on_boundary and not approved:
            add("D4-L030", "error",
                message + f" — security review required (label "
                f"{args.security_label!r} not present in CI metadata)",
                sidecar_path, rel["id"])
        else:
            add("D4-L031", "warning", message, sidecar_path, rel["id"])


def finish(diagnostics: List[Dict[str, Any]], sidecars: List[str], args,
           fail_exit: int) -> int:
    errors = [d for d in diagnostics if d["severity"] == "error"]
    warnings = [d for d in diagnostics if d["severity"] == "warning"]
    strict_extra = bool(args.strict_tickets) and any(
        d["code"] == DIAG_CODES["lint_ticket"] for d in warnings)
    passed = not errors and not strict_extra
    status = "pass" if passed else "fail"

    if args.json:
        print(json.dumps({
            "status": status,
            "sidecars": sidecars,
            "summary": {"errors": len(errors), "warnings": len(warnings)},
            "diagnostics": diagnostics,
        }, ensure_ascii=False))
    else:
        print(f"=== D4 Traceability & Drift Linter (v{VERSION}) ===")
        for path in sidecars:
            relevant = [d for d in diagnostics if d.get("path", "") == path]
            print(f"--- {path}")
            if not relevant:
                print("  ✓ no findings")
            for d in relevant:
                marker = "✗" if d["severity"] == "error" else "⚠"
                loc = f" [{d['id']}]" if d.get("id") else ""
                print(f"  {marker} {d['code']}{loc}: {d['message']}")
        other = [d for d in diagnostics
                 if d.get("path", "") not in set(sidecars)]
        if other:
            print("--- other findings")
            for d in other:
                marker = "✗" if d["severity"] == "error" else "⚠"
                loc = f" [{d['id']}]" if d.get("id") else ""
                source = f" ({d['path']})" if d.get("path") else ""
                print(f"  {marker} {d['code']}{loc}{source}: {d['message']}")
        print(f"summary: {len(errors)} error(s), {len(warnings)} warning(s)")
        print("✅ All D4 checks passed!" if passed
              else "❌ D4 validation failed.")

    if passed:
        return 0
    return fail_exit if (errors or strict_extra) else 0


if __name__ == "__main__":
    sys.exit(main())
