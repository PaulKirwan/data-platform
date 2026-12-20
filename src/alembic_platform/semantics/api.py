"""Ossie semantic API (CNT-SEMANTIC.CMP-SERVICE).

Serves the governed Ossie models (datasets, metrics, dimensions) over
HTTPS/JSON for BI tools and agents, and resolves each dataset's bound table
through Unity Catalog. Metric execution belongs to the query engine
(Spark Connect / JDBC clients); this API returns the executable SQL for a
metric so callers run it against governed tables.

ArchID = "SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE"
@arch-rel: REL-SEMANTIC-TELEMETRY-01
"""
from __future__ import annotations

import os
from pathlib import Path

import requests
import yaml
from fastapi import FastAPI, HTTPException

from alembic_platform.compute.pipelines.uc_auth import uc_headers
from alembic_platform.core.telemetry import install_fastapi

MODELS_DIR = Path(os.environ.get("MODELS_DIR", "/models"))
UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")
KYUUBI_HOST = os.environ.get("KYUUBI_HOST", "kyuubi")
KYUUBI_PORT = int(os.environ.get("KYUUBI_PORT", "10009"))
SPARK_THRIFT_HOST = os.environ.get("SPARK_THRIFT_HOST", "spark-sts")
SPARK_THRIFT_PORT = int(os.environ.get("SPARK_THRIFT_PORT", "10000"))
SEMANTIC_ENGINE = os.environ.get("SEMANTIC_ENGINE", "kyuubi")

app = FastAPI(title="Ossie Semantic API")
install_fastapi(app, "semantic", "SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-SERVICE")


def load_models() -> list[dict]:
    models = []
    for path in sorted(MODELS_DIR.glob("*.ossie.yaml")):
        models.append(yaml.safe_load(path.read_text()))
    return models


def table_exists(full_name: str) -> bool:
    try:
        response = requests.get(f"{UC_BASE}/tables/{full_name}", headers=uc_headers(), timeout=3)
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


def execute_sql(sql: str, engine: str | None = None) -> dict:
    from pyhive import hive

    # Ossie sources are catalog-qualified for the UC REST surface (platform.*);
    # the Kyuubi/Spark sessions name the same catalog `unity` (DEC-DP-019).
    selected = (engine or SEMANTIC_ENGINE).lower()
    if selected in ("spark", "spark-thrift", "spark_thrift"):
        connection = hive.Connection(
            host=SPARK_THRIFT_HOST,
            port=SPARK_THRIFT_PORT,
            username="anonymous",
            auth="NONE",
            database=os.environ.get("SPARK_THRIFT_DATABASE", "kappa"),
        )
        engine_name = "spark-thrift"
    elif selected == "kyuubi":
        connection = hive.Connection(
            host=KYUUBI_HOST,
            port=KYUUBI_PORT,
            username="anonymous",
            auth="NONE",
            # The platform catalog has no `default` schema; pin a real one so the
            # engine session opens cleanly (queries stay fully qualified).
            database=os.environ.get("KYUUBI_DATABASE", "kappa"),
        )
        engine_name = "kyuubi"
    else:
        raise ValueError(f"unknown semantic engine: {engine}")
    exec_sql = sql.replace("platform.", "unity.")
    try:
        cursor = connection.cursor()
        cursor.execute(exec_sql)
        rows = cursor.fetchall()
        columns = [c[0] for c in cursor.description] if cursor.description else []
    finally:
        connection.close()
    return {"sql": exec_sql, "columns": columns,
            "rows": [list(r) for r in rows], "engine": engine_name}


@app.post("/metrics/{name}/query")
def query_metric(name: str, engine: str | None = None) -> dict:
    definition = metric(name)
    try:
        result = execute_sql(definition["executable_sql"], engine=engine)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - surface engine failures explicitly
        raise HTTPException(status_code=503, detail=f"execution failed: {exc}") from exc
    return {"metric": name, **result}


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
