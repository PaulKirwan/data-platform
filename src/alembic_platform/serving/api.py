"""Curated data API (CNT-SERVING.CMP-RESTAPI / CMP-BITEMPORAL).

Serves the platform's data products over HTTPS/JSON: catalog listing, table
resolution, aggregated trip metrics and bi-temporal queries read through Unity
Catalog's Iceberg REST surface (PyIceberg). The Metrics Store scrapes the
Prometheus-format /metrics endpoint; the bi-temporal Grafana dashboard uses
those gauges, so no Grafana plugin is required (DEC-DP-021).

Bi-temporal semantics:
  * valid time      = pickup_datetime (when the trip occurred)
  * transaction time = Iceberg snapshot timestamp (when the row was committed)

ArchID = "SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI"
ArchID = "SYS-DATA-PLATFORM.CNT-SERVING.CMP-BITEMPORAL"
@arch-rel: REL-SERVING-TELEMETRY-01
"""
from __future__ import annotations

import os
from collections import defaultdict
from datetime import datetime, timezone

import pyarrow as pa
import pyarrow.compute as pc
import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

from alembic_platform.core.telemetry import install_fastapi

from alembic_platform.compute.pipelines.uc_auth import uc_headers, uc_token

UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")
ICEBERG_URI = os.environ.get(
    "ICEBERG_URI", "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg"
)
UC_CATALOG = os.environ.get("UC_CATALOG", "unity")
TABLE = os.environ.get("TRIPS_TABLE", "kappa.trips")
BITEMPORAL_FIELDS = ("pickup_datetime", "fare_amount", "trip_distance", "vendor_id")

app = FastAPI(title="Curated Data API")
install_fastapi(app, "serving", "SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI")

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
                "token": uc_token(),
                "s3.endpoint": os.environ.get("S3_ENDPOINT", "http://lakehouse:9000"),
                "s3.path-style-access": "true",
                "s3.access-key-id": os.environ.get("LAKEHOUSE_ROOT_USER", ""),
                "s3.secret-access-key": os.environ.get("LAKEHOUSE_ROOT_PASSWORD", ""),
                "s3.region": os.environ.get("AWS_REGION", "us-east-1"),
            },
        )
    return _catalog


def parse_timestamp(value: str | None, default: datetime | None = None) -> datetime | None:
    """Parse ISO-8601 (or `now`) into an aware UTC datetime."""
    if value is None or value == "":
        return default
    if value.lower() == "now":
        return datetime.now(timezone.utc)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def iso_ms(timestamp_ms: int) -> str:
    return datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc).isoformat()


def snapshot_info(snapshot) -> dict:
    summary = snapshot.summary
    props = (summary.additional_properties if summary else {}) or {}

    def number(key: str) -> int:
        try:
            return int(props.get(key, 0) or 0)
        except (TypeError, ValueError):
            return 0

    operation = getattr(summary.operation, "value", summary.operation) if summary else "unknown"
    return {
        "snapshot_id": str(snapshot.snapshot_id),
        "timestamp_ms": snapshot.timestamp_ms,
        "timestamp": iso_ms(snapshot.timestamp_ms),
        "operation": str(operation),
        "added_records": number("added-records"),
        "total_records": number("total-records"),
        "added_files": number("added-data-files"),
        "total_files": number("total-data-files"),
        "parent_snapshot_id": (
            str(snapshot.parent_snapshot_id) if snapshot.parent_snapshot_id else None
        ),
    }


def snapshot_as_of(table, as_of: datetime):
    """Latest snapshot committed at or before the requested transaction time."""
    snapshots = table.snapshots()
    if not snapshots:
        return None
    cutoff_ms = int(as_of.timestamp() * 1000)
    eligible = [s for s in snapshots if s.timestamp_ms <= cutoff_ms]
    return max(eligible, key=lambda s: s.timestamp_ms) if eligible else None


def scan_snapshot(table, snapshot) -> tuple[pa.Table, int]:
    arrow = table.scan(
        snapshot_id=snapshot.snapshot_id, selected_fields=BITEMPORAL_FIELDS
    ).to_arrow()
    return arrow, arrow.num_rows


def filter_valid_time(
    arrow: pa.Table, valid_from: datetime | None, valid_to: datetime | None
) -> pa.Table:
    mask = None
    field_type = arrow.schema.field("pickup_datetime").type
    if valid_from is not None:
        mask = pc.greater_equal(
            arrow["pickup_datetime"], pa.scalar(valid_from, type=field_type)
        )
    if valid_to is not None:
        condition = pc.less(arrow["pickup_datetime"], pa.scalar(valid_to, type=field_type))
        mask = condition if mask is None else pc.and_(mask, condition)
    return arrow.filter(mask) if mask is not None else arrow


def arrow_summary(arrow: pa.Table) -> dict:
    count = arrow.num_rows
    revenue = pc.sum(arrow["fare_amount"]).as_py() if count else 0.0
    distance = pc.mean(arrow["trip_distance"]).as_py() if count else 0.0
    first = pc.min(arrow["pickup_datetime"]).as_py() if count else None
    last = pc.max(arrow["pickup_datetime"]).as_py() if count else None
    return {
        "rows": count,
        "revenue": round(float(revenue or 0.0), 2),
        "avg_distance": round(float(distance or 0.0), 3),
        "first_trip": first.isoformat() if first else None,
        "last_trip": last.isoformat() if last else None,
    }


def event_date_metrics(arrow: pa.Table) -> tuple[dict[str, int], dict[str, float]]:
    rows: dict[str, int] = defaultdict(int)
    revenue: dict[str, float] = defaultdict(float)
    for pickup, fare in zip(
        arrow["pickup_datetime"].to_pylist(), arrow["fare_amount"].to_pylist()
    ):
        if pickup is None:
            continue
        day = pickup.date().isoformat()
        rows[day] += 1
        revenue[day] += float(fare or 0.0)
    return rows, revenue


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/catalog/tables")
def tables() -> dict:
    out = []
    for catalog in requests.get(f"{UC_BASE}/catalogs", headers=uc_headers(), timeout=5).json().get("catalogs", []):
        name = catalog["name"]
        schemas = requests.get(
            f"{UC_BASE}/schemas?catalog_name={name}", headers=uc_headers(), timeout=5
        ).json().get("schemas", [])
        for schema in schemas:
            found = requests.get(
                f"{UC_BASE}/tables?catalog_name={name}&schema_name={schema['name']}", headers=uc_headers(), timeout=5
            ).json().get("tables", [])
            out.extend(found)
    return {"tables": out}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    try:
        table = catalog().load_table(TABLE)
        snapshot = table.current_snapshot()
        if snapshot is None:
            arrow = pa.table({name: [] for name in BITEMPORAL_FIELDS})
        else:
            arrow, _ = scan_snapshot(table, snapshot)
        summary = arrow_summary(arrow)
        rows_by_day, revenue_by_day = event_date_metrics(arrow)
        snapshots = [snapshot_info(s) for s in table.snapshots()]
    except Exception as exc:  # noqa: BLE001 - surface as 503 for scrapers
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    lines = [
        "# HELP trips_rows Rows in the curated trips table",
        "# TYPE trips_rows gauge",
        f"trips_rows {summary['rows']}",
        "# HELP trips_revenue Total fare revenue",
        "# TYPE trips_revenue gauge",
        f"trips_revenue {summary['revenue']}",
        "# HELP trips_avg_distance Average trip distance",
        "# TYPE trips_avg_distance gauge",
        f"trips_avg_distance {summary['avg_distance']}",
        "# HELP bitemporal_current_rows Rows in the current Iceberg snapshot",
        "# TYPE bitemporal_current_rows gauge",
        f"bitemporal_current_rows {summary['rows']}",
        "# HELP bitemporal_current_revenue Revenue in the current snapshot",
        "# TYPE bitemporal_current_revenue gauge",
        f"bitemporal_current_revenue {summary['revenue']}",
        "# HELP bitemporal_current_avg_distance Average distance in the current snapshot",
        "# TYPE bitemporal_current_avg_distance gauge",
        f"bitemporal_current_avg_distance {summary['avg_distance']}",
        "# HELP bitemporal_snapshot_count Iceberg snapshots in the commit history",
        "# TYPE bitemporal_snapshot_count gauge",
        f"bitemporal_snapshot_count {len(snapshots)}",
        "# HELP bitemporal_snapshot_total_records Rows recorded in each Iceberg snapshot",
        "# TYPE bitemporal_snapshot_total_records gauge",
        "# HELP bitemporal_snapshot_added_records Rows added by each Iceberg snapshot",
        "# TYPE bitemporal_snapshot_added_records gauge",
    ]
    for info in snapshots:
        labels = (
            f'snapshot_id="{info["snapshot_id"]}",'
            f'snapshot_time="{info["timestamp"]}",'
            f'operation="{info["operation"]}"'
        )
        lines.append(f'bitemporal_snapshot_total_records{{{labels}}} {info["total_records"]}')
        lines.append(f'bitemporal_snapshot_added_records{{{labels}}} {info["added_records"]}')

    lines.extend(
        [
            "# HELP bitemporal_event_rows Rows per valid-time event date in the current snapshot",
            "# TYPE bitemporal_event_rows gauge",
            "# HELP bitemporal_event_revenue Revenue per valid-time event date in the current snapshot",
            "# TYPE bitemporal_event_revenue gauge",
        ]
    )
    for day in sorted(rows_by_day):
        lines.append(f'bitemporal_event_rows{{event_date="{day}"}} {rows_by_day[day]}')
        lines.append(
            f'bitemporal_event_revenue{{event_date="{day}"}} {revenue_by_day[day]:.2f}'
        )
    return "\n".join(lines) + "\n"


@app.get("/trips/summary")
def trips_summary() -> dict:
    try:
        table = catalog().load_table(TABLE)
        snapshot = table.current_snapshot()
        if snapshot is None:
            arrow = pa.table({name: [] for name in BITEMPORAL_FIELDS})
        else:
            arrow, _ = scan_snapshot(table, snapshot)
        summary = arrow_summary(arrow)
    except Exception as exc:  # noqa: BLE001 - surface as 503 for dashboards
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "table": TABLE,
        "rows": summary["rows"],
        "revenue": summary["revenue"],
        "avg_distance": summary["avg_distance"],
        "as_of": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/bitemporal/snapshots")
def bitemporal_snapshots() -> dict:
    try:
        table = catalog().load_table(TABLE)
        snapshots = [snapshot_info(s) for s in table.snapshots()]
    except Exception as exc:  # noqa: BLE001 - surface as 503 for dashboards
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"table": TABLE, "count": len(snapshots), "snapshots": snapshots}


@app.get("/bitemporal/summary")
def bitemporal_summary(
    valid_from: str | None = None,
    valid_to: str | None = None,
    as_of: str | None = None,
) -> dict:
    """State as of a transaction time, filtered to a valid-time window."""
    try:
        table = catalog().load_table(TABLE)
        transaction_time = parse_timestamp(as_of, datetime.now(timezone.utc))
        snapshot = snapshot_as_of(table, transaction_time)
        if snapshot is None:
            raise HTTPException(
                status_code=404,
                detail="no Iceberg snapshot exists at or before the requested as_of",
            )
        arrow, total = scan_snapshot(table, snapshot)
        filtered = filter_valid_time(
            arrow,
            parse_timestamp(valid_from),
            parse_timestamp(valid_to),
        )
        summary = arrow_summary(filtered)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 - surface as 503 for dashboards
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "table": TABLE,
        "as_of": transaction_time.isoformat(),
        "valid_from": parse_timestamp(valid_from).isoformat() if valid_from else None,
        "valid_to": parse_timestamp(valid_to).isoformat() if valid_to else None,
        "snapshot": snapshot_info(snapshot),
        "rows_in_snapshot": total,
        **summary,
    }
