"""Ontology builder (CNT-ONTOLOGY.CMP-BUILDER).

Harvests Unity Catalog metadata, the Ossie semantic models and the platform
ownership map into a SQLite ontology graph (entities + relations) that agents
resolve against before querying. Lineage is out of scope (DEC-DP-005).

ArchID = "SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER"
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

import requests

from apps.pipelines.uc_auth import uc_headers
import yaml

UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")
MODELS_DIR = Path(os.environ.get("MODELS_DIR", "/models"))
DB = os.environ.get("ONTOLOGY_DB", "/data/ontology.db")

OWNERS = {
    "bronze": "data-platform-team",
    "kappa": "data-platform-team",
    "default": "data-platform-team",
}


def init(db: sqlite3.Connection) -> None:
    db.executescript(
        """
        DROP TABLE IF EXISTS entities;
        DROP TABLE IF EXISTS relations;
        CREATE TABLE entities (id TEXT PRIMARY KEY, kind TEXT, name TEXT, owner TEXT, props TEXT);
        CREATE TABLE relations (src TEXT, dst TEXT, kind TEXT);
        """
    )


def entities_from_catalog() -> tuple[list[tuple], list[tuple]]:
    entities, relations = [], []
    for catalog in requests.get(f"{UC_BASE}/catalogs", headers=uc_headers(), timeout=5).json().get("catalogs", []):
        name = catalog["name"]
        entities.append((f"catalog:{name}", "catalog", name, catalog.get("owner"), "{}"))
        try:
            schemas = requests.get(
                f"{UC_BASE}/schemas?catalog_name={name}", headers=uc_headers(), timeout=5
            ).json().get("schemas", [])
        except requests.RequestException:
            schemas = []
        for schema in schemas:
            sid = f"schema:{name}.{schema['name']}"
            entities.append((sid, "schema", schema["name"], schema.get("owner"), "{}"))
            relations.append((f"catalog:{name}", sid, "contains"))
            tables = requests.get(
                f"{UC_BASE}/tables?catalog_name={name}&schema_name={schema['name']}",
                headers=uc_headers(), timeout=5,
            ).json().get("tables", [])
            for table in tables:
                full = f"{name}.{schema['name']}.{table['name']}"
                tid = f"table:{full}"
                entities.append(
                    (
                        tid,
                        "table",
                        table["name"],
                        OWNERS.get(schema["name"], OWNERS["default"]),
                        json.dumps(
                            {
                                "table_type": table.get("table_type"),
                                "format": table.get("data_source_format"),
                                "location": table.get("storage_location"),
                            }
                        ),
                    )
                )
                relations.append((sid, tid, "contains"))
    return entities, relations


def entities_from_semantics() -> tuple[list[tuple], list[tuple]]:
    entities, relations = [], []
    for path in sorted(MODELS_DIR.glob("*.ossie.yaml")):
        model = yaml.safe_load(path.read_text())
        mid = f"semantic:{model['name']}"
        entities.append((mid, "semantic_model", model["name"], OWNERS["default"], "{}"))
        for dataset in model.get("datasets", []):
            did = f"dataset:{model['name']}.{dataset['name']}"
            entities.append((did, "dataset", dataset["name"], OWNERS["default"], "{}"))
            relations.append((mid, did, "defines"))
            relations.append((did, f"table:{dataset['source']}", "binds_to"))
            for metric_def in dataset.get("metrics", []):
                metric_id = f"metric:{model['name']}.{metric_def['name']}"
                entities.append(
                    (
                        metric_id,
                        "metric",
                        metric_def["name"],
                        OWNERS["default"],
                        json.dumps({"sql": metric_def["expression"]["sql"]}),
                    )
                )
                relations.append((did, metric_id, "exposes"))
    return entities, relations


def rebuild() -> dict:
    """Rebuild the SQLite ontology graph and return its counts."""
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB)
    try:
        init(db)
        catalog_entities, catalog_relations = entities_from_catalog()
        semantic_entities, semantic_relations = entities_from_semantics()
        entities = catalog_entities + semantic_entities
        relations = catalog_relations + semantic_relations
        db.executemany("INSERT OR REPLACE INTO entities VALUES (?,?,?,?,?)", entities)
        db.executemany("INSERT INTO relations VALUES (?,?,?)", relations)
        db.commit()
        return {"entities": len(entities), "relations": len(relations), "db": DB}
    finally:
        db.close()


def main() -> None:
    result = rebuild()
    print(
        f"ONTOLOGY-OK entities={result['entities']} relations={result['relations']} "
        f"db={result['db']}"
    )


if __name__ == "__main__":
    main()
