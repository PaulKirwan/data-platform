"""Ontology builder (CNT-ONTOLOGY.CMP-BUILDER).

Harvests Unity Catalog metadata, the Ossie semantic models and the platform
ownership map into a SQLite ontology graph (entities + relations) that agents
resolve against before querying. A Git-reviewed curation manifest
(``curation.yaml``) adds manual domain concepts and cross-layer relations on
every rebuild. Lineage is out of scope (DEC-DP-005).

ArchID = "SYS-DATA-PLATFORM.CNT-ONTOLOGY.CMP-BUILDER"
@arch-rel: REL-ENG-ONTOLOGY-01
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

import requests

from alembic_platform.compute.pipelines.uc_auth import uc_headers
import yaml

UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")
MODELS_DIR = Path(os.environ.get("MODELS_DIR", "/models"))
DB = os.environ.get("ONTOLOGY_DB", "/data/ontology.db")
CURATION_FILE = Path(
    os.environ.get("ONTOLOGY_CURATION_FILE", str(Path(__file__).with_name("curation.yaml")))
)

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


def load_curation(path: str | Path | None = None) -> dict:
    """Load and validate the Git-reviewed manual curation manifest."""
    curation_path = Path(path or CURATION_FILE)
    if not curation_path.exists():
        return {"version": "1.0", "path": str(curation_path), "entities": [], "relations": []}
    raw = yaml.safe_load(curation_path.read_text()) or {}
    if not isinstance(raw, dict):
        raise RuntimeError(f"{curation_path}: curation manifest must be a mapping")
    raw_entities = raw.get("entities", []) or []
    raw_relations = raw.get("relations", []) or []
    if not isinstance(raw_entities, list) or not isinstance(raw_relations, list):
        raise RuntimeError(f"{curation_path}: entities and relations must be lists")

    entities: list[dict] = []
    seen_entities: set[str] = set()
    for item in raw_entities:
        if not isinstance(item, dict):
            raise RuntimeError(f"{curation_path}: entity must be a mapping")
        for key in ("id", "kind", "name"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise RuntimeError(f"{curation_path}: entity missing {key!r}")
        entity_id = item["id"].strip()
        if entity_id in seen_entities:
            raise RuntimeError(f"{curation_path}: duplicate curated entity {entity_id}")
        seen_entities.add(entity_id)
        props = item.get("props") or {}
        if not isinstance(props, dict):
            raise RuntimeError(f"{curation_path}: entity {entity_id} props must be a mapping")
        entities.append(
            {
                "id": entity_id,
                "kind": item["kind"].strip(),
                "name": item["name"].strip(),
                "owner": str(item.get("owner") or "data-platform-team"),
                "props": props,
            }
        )

    relations: list[dict] = []
    for item in raw_relations:
        if not isinstance(item, dict):
            raise RuntimeError(f"{curation_path}: relation must be a mapping")
        for key in ("src", "dst", "kind"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise RuntimeError(f"{curation_path}: relation missing {key!r}")
        relations.append(
            {
                "src": item["src"].strip(),
                "dst": item["dst"].strip(),
                "kind": item["kind"].strip(),
                "note": str(item.get("note") or ""),
            }
        )
    return {
        "version": str(raw.get("version", "1.0")),
        "path": str(curation_path),
        "entities": entities,
        "relations": relations,
    }


def curation_records(path: str | Path | None = None) -> tuple[list[tuple], list[tuple], dict]:
    manifest = load_curation(path)
    entities = [
        (
            item["id"],
            item["kind"],
            item["name"],
            item["owner"],
            json.dumps(item["props"], sort_keys=True),
        )
        for item in manifest["entities"]
    ]
    relations = [(item["src"], item["dst"], item["kind"]) for item in manifest["relations"]]
    return entities, relations, manifest


def rebuild() -> dict:
    """Rebuild the SQLite ontology graph and return its counts."""
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB)
    try:
        init(db)
        catalog_entities, catalog_relations = entities_from_catalog()
        semantic_entities, semantic_relations = entities_from_semantics()
        curated_entities, curated_relations, _manifest = curation_records()
        known_ids = {item[0] for item in catalog_entities + semantic_entities + curated_entities}
        missing = sorted(
            {
                endpoint
                for src, dst, _kind in curated_relations
                for endpoint in (src, dst)
                if endpoint not in known_ids
            }
        )
        if missing:
            raise RuntimeError(
                "curated ontology relations reference unknown entities: "
                + ", ".join(missing)
            )
        entities = catalog_entities + semantic_entities + curated_entities
        relations = catalog_relations + semantic_relations + curated_relations
        # Keep the graph deterministic and free of duplicate derived/curated rows.
        unique_relations: list[tuple] = []
        seen_relations: set[tuple] = set()
        for relation in relations:
            if relation not in seen_relations:
                seen_relations.add(relation)
                unique_relations.append(relation)
        relations = unique_relations
        db.executemany("INSERT OR REPLACE INTO entities VALUES (?,?,?,?,?)", entities)
        db.executemany("INSERT INTO relations VALUES (?,?,?)", relations)
        db.commit()
        return {
            "entities": len(entities),
            "relations": len(relations),
            "curated_entities": len(curated_entities),
            "curated_relations": len(curated_relations),
            "db": DB,
        }
    finally:
        db.close()


def main() -> None:
    result = rebuild()
    print(
        f"ONTOLOGY-OK entities={result['entities']} relations={result['relations']} "
        f"curated_entities={result['curated_entities']} "
        f"curated_relations={result['curated_relations']} db={result['db']}"
    )


if __name__ == "__main__":
    main()
