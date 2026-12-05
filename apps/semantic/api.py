"""Ossie semantic API (CNT-SEMANTIC.CMP-SERVICE).

Serves the governed Ossie models (datasets, metrics, dimensions) over
HTTPS/JSON for BI tools and agents, and resolves each dataset's bound table
through Unity Catalog. Metric execution belongs to the query engine
(Spark Connect / JDBC clients); this API returns the executable SQL for a
metric so callers run it against governed tables.

ArchID = "SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE"
"""
from __future__ import annotations

import os
from pathlib import Path

import requests
import yaml
from fastapi import FastAPI, HTTPException

MODELS_DIR = Path(os.environ.get("MODELS_DIR", "/models"))
UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")

app = FastAPI(title="Ossie Semantic API")


def load_models() -> list[dict]:
    models = []
    for path in sorted(MODELS_DIR.glob("*.ossie.yaml")):
        models.append(yaml.safe_load(path.read_text()))
    return models


def table_exists(full_name: str) -> bool:
    try:
        response = requests.get(f"{UC_BASE}/tables/{full_name}", timeout=3)
        return response.ok
    except requests.RequestException:
        return False


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "models": len(load_models())}


@app.get("/models")
def models() -> dict:
    return {"models": load_models()}


@app.get("/datasets")
def datasets() -> dict:
    out = []
    for model in load_models():
        for dataset in model.get("datasets", []):
            out.append(
                {
                    "model": model["name"],
                    "dataset": dataset["name"],
                    "source": dataset["source"],
                    "bound": table_exists(dataset["source"]),
                    "metrics": [m["name"] for m in dataset.get("metrics", [])],
                }
            )
    return {"datasets": out}


@app.get("/metrics/{name}")
def metric(name: str) -> dict:
    for model in load_models():
        for dataset in model.get("datasets", []):
            for metric_def in dataset.get("metrics", []):
                if metric_def["name"] == name:
                    return {
                        "name": name,
                        "dataset": dataset["name"],
                        "source": dataset["source"],
                        "sql": metric_def["expression"]["sql"],
                        "executable_sql": (
                            f"SELECT {metric_def['expression']['sql']} "
                            f"FROM {dataset['source']}"
                        ),
                        "datatype": metric_def.get("datatype"),
                    }
    raise HTTPException(status_code=404, detail=f"unknown metric {name}")
