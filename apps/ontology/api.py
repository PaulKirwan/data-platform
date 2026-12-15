"""Ontology Graph Store API (CNT-ONTOLOGY.CMP-GRAPH).

Serves ontology entities and relations from the SQLite graph for agent
resolution queries.

ArchID = "SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-GRAPH"
@arch-rel: REL-ONTOLOGY-TELEMETRY-01
"""
from __future__ import annotations

import os
import sqlite3

from fastapi import FastAPI, HTTPException

from apps.telemetry import install_fastapi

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
