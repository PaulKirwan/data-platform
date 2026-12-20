"""Ontology Graph Store API (CNT-ONTOLOGY.CMP-GRAPH).

Serves ontology entities and relations from the SQLite graph for agent
resolution queries.

ArchID = "SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH"
@arch-rel: REL-ONTOLOGY-TELEMETRY-01
"""
from __future__ import annotations

import os
import sqlite3

from fastapi import FastAPI, HTTPException, Request

from alembic_platform.core.authz import AuthError, authenticate_header, require_role
from alembic_platform.semantics.ontology import build as ontology_build
from alembic_platform.core.telemetry import emit_audit, install_fastapi

DB = os.environ.get("ONTOLOGY_DB", "/data/ontology.db")

app = FastAPI(title="Ontology Graph API")
install_fastapi(app, "ontology", "SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH")


def query(sql: str, args: tuple = ()):
    if not os.path.exists(DB):
        raise HTTPException(status_code=503, detail="ontology graph not built")
    conn = sqlite3.connect(DB)
    try:
        return [dict(zip([c[0] for c in conn.execute(sql, args).description], row))
                for row in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "graph": os.path.exists(DB)}


@app.get("/entities")
def entities(kind: str | None = None) -> dict:
    if kind:
        return {"entities": query("SELECT * FROM entities WHERE kind = ?", (kind,))}
    return {"entities": query("SELECT * FROM entities")}


@app.get("/entities/{entity_id:path}")
def entity(entity_id: str) -> dict:
    rows = query("SELECT * FROM entities WHERE id = ?", (entity_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="entity not found")
    relations = query(
        "SELECT * FROM relations WHERE src = ? OR dst = ?", (entity_id, entity_id)
    )
    return {"entity": rows[0], "relations": relations}


@app.get("/relations")
def relations(kind: str | None = None) -> dict:
    if kind:
        return {"relations": query("SELECT * FROM relations WHERE kind = ?", (kind,))}
    return {"relations": query("SELECT * FROM relations")}


@app.get("/curation")
def curation() -> dict:
    """Return the Git-reviewed manual curation manifest (read-only)."""
    return ontology_build.load_curation()


@app.post("/rebuild")
def rebuild(request: Request) -> dict:
    """Rebuild the ontology graph on behalf of an authenticated operator."""
    try:
        principal = authenticate_header(request.headers.get("authorization"))
        require_role(principal, "operator")
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    try:
        result = ontology_build.rebuild()
    except Exception as exc:  # noqa: BLE001 - surface rebuild failures to the orchestrator
        raise HTTPException(status_code=500, detail=f"ontology rebuild failed: {exc}") from exc
    emit_audit(
        "ontology",
        "SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER",
        "ontology rebuild",
        attributes={
            "actor": principal.audience or principal.subject,
            "entities": result["entities"],
            "relations": result["relations"],
            "curated_relations": result.get("curated_relations", 0),
        },
    )
    message = (
        f"ONTOLOGY-OK entities={result['entities']} relations={result['relations']} "
        f"curated_entities={result.get('curated_entities', 0)} "
        f"curated_relations={result.get('curated_relations', 0)} db={result['db']}"
    )
    return {"status": "ok", "message": message, **result}
