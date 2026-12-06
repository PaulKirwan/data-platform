"""Curated data API (CNT-SERVING.CMP-RESTAPI).

Serves the platform's data products over HTTPS/JSON: catalog listing, table
resolution, and aggregated trip metrics read through Unity Catalog's Iceberg
REST surface (PyIceberg). Grafana's Infinity datasource consumes these
endpoints (REL-GRAFANA-SERVING-01).

ArchID = "SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI"
"""
from __future__ import annotations

import os
from datetime import datetime, timezone

import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")
ICEBERG_URI = os.environ.get(
    "ICEBERG_URI", "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg"
)
UC_CATALOG = os.environ.get("UC_CATALOG", "unity")
TABLE = os.environ.get("TRIPS_TABLE", "kappa.trips")

app = FastAPI(title="Curated Data API")

_catalog = None


def catalog():
    global _catalog
    if _catalog is None:
        from pyiceberg.catalog import load_catalog

        _catalog = load_catalog(
            UC_CATALOG,
            **{
                "type": "rest",
                "uri": ICEBERG_URI,
                "warehouse": UC_CATALOG,
                "token": "not-used",
                "s3.endpoint": os.environ.get("S3_ENDPOINT", "http://lakehouse:9000"),
                "s3.path-style-access": "true",
                "s3.access-key-id": os.environ.get("LAKEHOUSE_ROOT_USER", ""),
                "s3.secret-access-key": os.environ.get("LAKEHOUSE_ROOT_PASSWORD", ""),
                "s3.region": os.environ.get("AWS_REGION", "us-east-1"),
            },
        )
    return _catalog


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/catalog/tables")
def tables() -> dict:
    out = []
    for catalog in requests.get(f"{UC_BASE}/catalogs", timeout=5).json().get("catalogs", []):
        name = catalog["name"]
        schemas = requests.get(
            f"{UC_BASE}/schemas?catalog_name={name}", timeout=5
        ).json().get("schemas", [])
        for schema in schemas:
            found = requests.get(
                f"{UC_BASE}/tables?catalog_name={name}&schema_name={schema['name']}", timeout=5
            ).json().get("tables", [])
            out.extend(found)
    return {"tables": out}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    summary = trips_summary()
    return (
        "# HELP trips_rows Rows in the curated trips table\n"
        "# TYPE trips_rows gauge\n"
        f"trips_rows {summary['rows']}\n"
        "# HELP trips_revenue Total fare revenue\n"
        "# TYPE trips_revenue gauge\n"
        f"trips_revenue {summary['revenue']}\n"
        "# HELP trips_avg_distance Average trip distance\n"
        "# TYPE trips_avg_distance gauge\n"
        f"trips_avg_distance {summary['avg_distance']}\n"
    )


@app.get("/trips/summary")
def trips_summary() -> dict:
    try:
        table = catalog().load_table(TABLE)
        arrow = table.scan(
            selected_fields=("fare_amount", "trip_distance", "vendor_id")
        ).to_arrow()
    except Exception as exc:  # noqa: BLE001 - surface as 503 for dashboards
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    import pyarrow.compute as pc

    count = arrow.num_rows
    revenue = pc.sum(arrow["fare_amount"]).as_py() or 0.0
    distance = pc.mean(arrow["trip_distance"]).as_py() or 0.0
    return {
        "table": TABLE,
        "rows": count,
        "revenue": round(float(revenue), 2),
        "avg_distance": round(float(distance), 3),
        "as_of": datetime.now(timezone.utc).isoformat(),
    }
