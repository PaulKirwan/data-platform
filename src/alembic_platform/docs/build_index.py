#!/usr/bin/env python3
"""Build the read-only documentation index for the docs MCP server.

Reads Markdown under docs/, the D4 sidecar and the structured connection
catalog, then writes a SQLite database with FTS5 sections, the architecture
graph, decision records and data sources.

ArchID = "SYS-DATA-PLATFORM.CNT-DOCS.CMP-INDEX"
# @arch-id: SYS-DATA-PLATFORM.CNT-DOCS.CMP-INDEX
# @arch-id: SYS-DATA-PLATFORM.CNT-DOCS.CMP-USERGUIDE
# @arch-id: SYS-DATA-PLATFORM.CNT-DOCS.CMP-ARCHVIEWS
# @arch-rel: REL-DOCS-DOCS-04
# @arch-rel: REL-DOCS-DOCS-05

Usage:
    python3 src/alembic_platform/docs/build_index.py \
      --docs docs --arch system.arch.yaml \
      --sources docs/connecting/sources.yaml \
      --out build/docs.db
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

SCHEMA_VERSION = "1"
HEADING_RE = re.compile(r"^(#{2,3})\s+(.+?)\s*$", re.MULTILINE)
TITLE_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
DECISION_RE = re.compile(r"^##\s+(DEC-(?:DP|CP)-\d+)\s+[—-]\s+(.+?)\s*$", re.MULTILINE)
STATUS_RE = re.compile(r"^-\s+\*\*Status:\*\*\s+(.+?)\s*$", re.MULTILINE)
DATE_RE = re.compile(r"^-\s+\*\*Date:\*\*\s+(.+?)\s*$", re.MULTILINE)


def slugify(value: str) -> str:
    value = re.sub(r"<[^>]+>", "", value)
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return value or "section"


def scope_for(relative: str) -> str:
    if relative == "index.md":
        return "home"
    if relative.startswith("domains/delivery/control-plane/architecture/"):
        return "architecture"
    if relative.startswith("architecture/"):
        return "architecture"
    if relative == "decisions.md" or relative.endswith("/decisions.md"):
        return "decisions"
    if relative.startswith("planning/") or "/planning/" in relative:
        return "planning"
    if relative.startswith("evidence/") or "/evidence/" in relative:
        return "evidence"
    if relative.startswith(("start/", "connecting/", "domains/")):
        return "user"
    return "reference"


def page_title(text: str, fallback: str) -> str:
    match = TITLE_RE.search(text)
    if match:
        return re.sub(r"`", "", match.group(1)).strip()
    return fallback


def clean_content(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    return text.strip()


def fts_content(text: str) -> str:
    # Code fences add syntax noise to lexical search; keep prose only.
    return re.sub(r"```.*?```", " ", text, flags=re.DOTALL)


def split_sections(path: str, scope: str, title: str, text: str) -> list[dict[str, Any]]:
    matches = list(HEADING_RE.finditer(text))
    sections: list[dict[str, Any]] = []
    seen: dict[str, int] = {}

    def add(heading: str, level: int, body: str, anchor: str) -> None:
        base = anchor or slugify(heading)
        count = seen.get(base, 0)
        seen[base] = count + 1
        final_anchor = base if count == 0 else f"{base}-{count + 1}"
        sections.append(
            {
                "id": f"{path}#{final_anchor}",
                "path": path,
                "scope": scope,
                "page_title": title,
                "heading": heading,
                "level": level,
                "anchor": final_anchor,
                "content": clean_content(body),
            }
        )

    preamble = text[: matches[0].start()] if matches else text
    add(title, 1, preamble, "")

    for index, match in enumerate(matches):
        level = len(match.group(1))
        heading = re.sub(r"`", "", match.group(2)).strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        add(heading, level, text[start:end], "")
    return sections


def load_architecture(arch_path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    model = yaml.safe_load(arch_path.read_text(encoding="utf-8")) or {}
    system = model.get("system", {}) or {}
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = [
        {
            "id": rel.get("id"),
            "source": rel.get("source"),
            "target": rel.get("target"),
            "label": rel.get("label"),
            "description": rel.get("description"),
            "protocol": rel.get("protocol"),
            "sync": 1 if rel.get("sync") else 0,
            "status": rel.get("status"),
            "data_classification": rel.get("data_classification"),
            "resilience": rel.get("resilience"),
        }
        for rel in system.get("relationships", []) or []
    ]

    def add(
        entity: dict[str, Any],
        kind: str,
        parent_id: str | None = None,
    ) -> None:
        entities.append(
            {
                "id": entity.get("id"),
                "kind": kind,
                "name": entity.get("name"),
                "description": entity.get("description"),
                "type": entity.get("type"),
                "status": entity.get("status"),
                "tech_stack": json.dumps(entity.get("tech_stack", [])),
                "owner": entity.get("owner"),
                "parent_id": parent_id,
            }
        )

    add(
        {
            "id": system.get("id"),
            "name": system.get("name"),
            "description": system.get("description"),
            "type": "system",
            "status": "active",
        },
        "system",
    )
    for container in system.get("containers", []) or []:
        add(container, "container")
        for component in container.get("components", []) or []:
            add(component, "component", container.get("id"))
    for external in system.get("externals", []) or []:
        add(external, "external")
    for person in system.get("persons", []) or []:
        add(person, "person")
    return entities, relationships


def parse_decisions(text: str) -> list[dict[str, Any]]:
    matches = list(DECISION_RE.finditer(text))
    records: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        status = STATUS_RE.search(body)
        date = DATE_RE.search(body)
        records.append(
            {
                "id": match.group(1),
                "title": match.group(2).strip(),
                "status": status.group(1).strip() if status else "unknown",
                "date": date.group(1).strip() if date else None,
                "content": clean_content(body),
            }
        )
    return records


def load_sources(sources_path: Path | None) -> list[dict[str, Any]]:
    if not sources_path or not sources_path.exists():
        return []
    payload = yaml.safe_load(sources_path.read_text(encoding="utf-8")) or {}
    rows: list[dict[str, Any]] = []
    for source in payload.get("sources", []) or []:
        rows.append(
            {
                "id": source.get("id"),
                "name": source.get("name"),
                "driver": source.get("driver"),
                "endpoint": source.get("endpoint"),
                "database_name": source.get("database"),
                "username": source.get("username"),
                "username_env": source.get("username_env"),
                "auth": source.get("auth"),
                "credentials_env": json.dumps(source.get("credentials_env", [])),
                "status": source.get("status"),
                "tier": source.get("tier"),
                "doc": source.get("doc"),
                "summary": source.get("summary"),
                "caveats": json.dumps(source.get("caveats", [])),
                "objects": json.dumps(source.get("objects", [])),
            }
        )
    return rows


def build(docs_dir: Path, arch_path: Path, sources_path: Path, out_path: Path, extra_arch_paths: list[Path] | None = None) -> dict[str, Any]:
    if not docs_dir.is_dir():
        raise SystemExit(f"docs directory not found: {docs_dir}")
    if not arch_path.is_file():
        raise SystemExit(f"architecture sidecar not found: {arch_path}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()

    db = sqlite3.connect(out_path)
    db.executescript(
        """
        PRAGMA journal_mode = OFF;
        PRAGMA synchronous = OFF;
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE pages (
            path TEXT PRIMARY KEY,
            scope TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            word_count INTEGER NOT NULL
        );
        CREATE TABLE sections (
            id TEXT PRIMARY KEY,
            path TEXT NOT NULL,
            scope TEXT NOT NULL,
            page_title TEXT NOT NULL,
            heading TEXT NOT NULL,
            level INTEGER NOT NULL,
            anchor TEXT NOT NULL,
            content TEXT NOT NULL
        );
        CREATE VIRTUAL TABLE docs_fts USING fts5(
            section_id UNINDEXED,
            path UNINDEXED,
            scope UNINDEXED,
            page_title,
            heading,
            content,
            tokenize = 'porter unicode61'
        );
        CREATE TABLE arch_entities (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            name TEXT,
            description TEXT,
            type TEXT,
            status TEXT,
            tech_stack TEXT,
            owner TEXT,
            parent_id TEXT
        );
        CREATE TABLE arch_relationships (
            id TEXT PRIMARY KEY,
            source TEXT,
            target TEXT,
            label TEXT,
            description TEXT,
            protocol TEXT,
            sync INTEGER,
            status TEXT,
            data_classification TEXT,
            resilience TEXT
        );
        CREATE TABLE decisions (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            status TEXT,
            date TEXT,
            content TEXT NOT NULL
        );
        CREATE TABLE data_sources (
            id TEXT PRIMARY KEY,
            name TEXT,
            driver TEXT,
            endpoint TEXT,
            database_name TEXT,
            username TEXT,
            username_env TEXT,
            auth TEXT,
            credentials_env TEXT,
            status TEXT,
            tier TEXT,
            doc TEXT,
            summary TEXT,
            caveats TEXT,
            objects TEXT
        );
        """
    )

    doc_count = 0
    section_count = 0
    for md in sorted(docs_dir.rglob("*.md")):
        relative = md.relative_to(docs_dir).as_posix()
        if relative.startswith("."):
            continue
        text = md.read_text(encoding="utf-8")
        scope = scope_for(relative)
        title = page_title(text, md.stem)
        content = clean_content(text)
        words = len(re.findall(r"\w+", fts_content(content)))
        db.execute(
            "INSERT INTO pages(path, scope, title, content, word_count) VALUES (?, ?, ?, ?, ?)",
            (relative, scope, title, content, words),
        )
        doc_count += 1
        for section in split_sections(relative, scope, title, text):
            db.execute(
                "INSERT INTO sections(id, path, scope, page_title, heading, level, anchor, content) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    section["id"],
                    section["path"],
                    section["scope"],
                    section["page_title"],
                    section["heading"],
                    section["level"],
                    section["anchor"],
                    section["content"],
                ),
            )
            db.execute(
                "INSERT INTO docs_fts(section_id, path, scope, page_title, heading, content) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    section["id"],
                    section["path"],
                    section["scope"],
                    section["page_title"],
                    section["heading"],
                    fts_content(section["content"]),
                ),
            )
            section_count += 1

    extra_arch_paths = list(extra_arch_paths or [])
    snapshot_sidecar = docs_dir / "domains" / "delivery" / "control-plane" / "system.arch.yaml"
    if snapshot_sidecar.is_file() and snapshot_sidecar.resolve() not in {p.resolve() for p in extra_arch_paths}:
        extra_arch_paths.append(snapshot_sidecar)
    entities, relationships = load_architecture(arch_path)
    extra_sidecars = [arch_path]
    for extra_path in extra_arch_paths:
        if extra_path.is_file():
            extra_entities, extra_relationships = load_architecture(extra_path)
            entities.extend(extra_entities)
            relationships.extend(extra_relationships)
            extra_sidecars.append(extra_path)
    db.executemany(
        "INSERT INTO arch_entities(id, kind, name, description, type, status, tech_stack, owner, parent_id) "
        "VALUES (:id, :kind, :name, :description, :type, :status, :tech_stack, :owner, :parent_id)",
        entities,
    )
    db.executemany(
        "INSERT INTO arch_relationships(id, source, target, label, description, protocol, sync, status, data_classification, resilience) "
        "VALUES (:id, :source, :target, :label, :description, :protocol, :sync, :status, :data_classification, :resilience)",
        relationships,
    )

    decisions = []
    decision_files = [docs_dir / "decisions.md"]
    cp_decisions = docs_dir / "domains" / "delivery" / "control-plane" / "decisions.md"
    if cp_decisions.is_file():
        decision_files.append(cp_decisions)
    for decision_file in decision_files:
        decisions.extend(parse_decisions(decision_file.read_text(encoding="utf-8")))
    db.executemany(
        "INSERT INTO decisions(id, title, status, date, content) VALUES (:id, :title, :status, :date, :content)",
        decisions,
    )

    sources = load_sources(sources_path)
    db.executemany(
        "INSERT INTO data_sources(id, name, driver, endpoint, database_name, username, username_env, auth, credentials_env, status, tier, doc, summary, caveats, objects) "
        "VALUES (:id, :name, :driver, :endpoint, :database_name, :username, :username_env, :auth, :credentials_env, :status, :tier, :doc, :summary, :caveats, :objects)",
        sources,
    )

    digest = hashlib.sha256(arch_path.read_bytes()).hexdigest()
    built_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    meta = {
        "schema_version": SCHEMA_VERSION,
        "built_at": built_at,
        "sidecar_sha256": digest,
        "doc_count": str(doc_count),
        "section_count": str(section_count),
        "entity_count": str(len(entities)),
        "relationship_count": str(len(relationships)),
        "decision_count": str(len(decisions)),
        "source_count": str(len(sources)),
    }
    db.executemany("INSERT INTO meta(key, value) VALUES (?, ?)", meta.items())
    db.commit()
    db.execute("INSERT INTO docs_fts(docs_fts) VALUES ('optimize')")
    db.commit()
    db.close()
    return {
        "documents": doc_count,
        "sections": section_count,
        "entity_count": len(entities),
        "relationship_count": len(relationships),
        "decision_count": len(decisions),
        "source_count": len(sources),
        "built_at": built_at,
        "sidecar_sha256": digest,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="build_index.py")
    parser.add_argument("--docs", default="docs")
    parser.add_argument("--arch", default="system.arch.yaml")
    parser.add_argument("--extra-arch", action="append", default=[],
                        help="additional D4 sidecar(s), e.g. published control-plane snapshot")
    parser.add_argument("--sources", default="docs/connecting/sources.yaml")
    parser.add_argument("--out", default="build/docs.db")
    args = parser.parse_args(argv)

    summary = build(
        docs_dir=Path(args.docs),
        arch_path=Path(args.arch),
        extra_arch_paths=[Path(p) for p in args.extra_arch],
        sources_path=Path(args.sources),
        out_path=Path(args.out),
    )
    print(
        "DOCS-INDEX-OK "
        f"documents={summary['documents']} sections={summary['sections']} "
        f"entities={summary['entity_count']} relationships={summary['relationship_count']} "
        f"decisions={summary['decision_count']} sources={summary['source_count']} "
        f"out={args.out}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
