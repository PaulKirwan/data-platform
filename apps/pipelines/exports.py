"""Gold Export Publisher (CNT-PIPELINES.CMP-EXPORTS, DEC-DP-019/020).

Publishes the BI-facing external export `exports.trips_by_vendor`:
reads the governed kappa table through PyIceberg/UC, aggregates per vendor,
writes a parquet file under the platform export prefix (S3), and registers
the external PARQUET table through the Unity Catalog REST API. Kyuubi's
Spark 3.5 + iceberg 1.11 engine pool serves this table set.

ArchID = "SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-EXPORTS"
"""
from __future__ import annotations

import io
import os

import pyarrow as pa
import pyarrow.parquet as pq
import requests
import s3fs
from pyiceberg.catalog import load_catalog

UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")
CATALOG = os.environ.get("UC_CATALOG", "platform")
BUCKET = os.environ.get("LAKEHOUSE_BUCKET", "lakehouse")
ENDPOINT = os.environ.get("S3_ENDPOINT", "http://lakehouse:9000")
KEY = os.environ.get("LAKEHOUSE_ROOT_USER", "")
SECRET = os.environ.get("LAKEHOUSE_ROOT_PASSWORD", "")
REGION = os.environ.get("AWS_REGION", "us-east-1")

EXPORT = "exports.trips_by_vendor"
LOCATION = f"s3://{BUCKET}/platform/exports/trips_by_vendor"

# Trip-level BI snapshot for Cube/Metabase. This is a disposable Parquet
# snapshot, not an Iceberg table: it is overwritten in place on each export so
# DuckDB's read_parquet() always sees exactly one current file.
TRIPS_BI = f"s3://{BUCKET}/platform/bi/trips/latest.parquet"
TRIPS_BI_KEY = f"{BUCKET}/platform/bi/trips/latest.parquet"

TRIPS_ARROW_SCHEMA = pa.schema(
    [
        pa.field("vendor_id", pa.int32()),
        pa.field("pickup_datetime", pa.timestamp("us")),
        pa.field("dropoff_datetime", pa.timestamp("us")),
        pa.field("passenger_count", pa.int32()),
        pa.field("trip_distance", pa.float64()),
        pa.field("pickup_location_id", pa.int32()),
        pa.field("dropoff_location_id", pa.int32()),
        pa.field("fare_amount", pa.float64()),
        pa.field("trip_key", pa.string()),
    ]
)


def catalog():
    return load_catalog(
        CATALOG,
        **{
            "type": "rest",
            "uri": os.environ.get(
                "ICEBERG_URI", "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg"
            ),
            "warehouse": CATALOG,
            "token": "not-used",
            "s3.endpoint": ENDPOINT,
            "s3.path-style-access": "true",
            "s3.access-key-id": KEY,
            "s3.secret-access-key": SECRET,
            "s3.region": REGION,
        },
    )


def s3():
    return s3fs.S3FileSystem(
        key=KEY,
        secret=SECRET,
        endpoint_url=ENDPOINT,
        client_kwargs={"region_name": REGION},
        config_kwargs={"s3": {"addressing_style": "path"}},
    )


SCHEMA = None


def export_table():
    from pyiceberg.partitioning import PartitionSpec
    from pyiceberg.schema import Schema
    from pyiceberg.types import DoubleType, IntegerType, LongType, NestedField

    global SCHEMA
    SCHEMA = Schema(
        NestedField(1, "vendor_id", IntegerType(), required=True),
        NestedField(2, "trips", LongType(), required=True),
        NestedField(3, "revenue", DoubleType(), required=False),
        NestedField(4, "avg_distance", DoubleType(), required=False),
    )
    cat = catalog()
    cat.create_namespace_if_not_exists("exports")
    try:
        return cat.load_table(EXPORT)
    except Exception:  # noqa: BLE001 - not created yet
        # External Iceberg table with an explicit location: the Iceberg REST
        # surface can serve it to Kyuubi (a PARQUET external table cannot).
        return cat.create_table(
            EXPORT, schema=SCHEMA, location=LOCATION, partition_spec=PartitionSpec()
        )


def publish_trips_snapshot() -> int:
    """Write a single Parquet snapshot of lambda.trips for Cube/DuckDB."""
    source = catalog().load_table("lambda.trips").scan().to_arrow()
    columns = [field.name for field in TRIPS_ARROW_SCHEMA]
    missing = [name for name in columns if name not in source.column_names]
    if missing:
        raise RuntimeError(f"lambda.trips is missing columns: {missing}")
    arrow = source.select(columns).cast(TRIPS_ARROW_SCHEMA)
    with s3().open(TRIPS_BI_KEY, "wb") as handle:
        pq.write_table(arrow, handle, compression="snappy")
    print(f"TRIPS-BI-OK rows={arrow.num_rows} path={TRIPS_BI}")
    return arrow.num_rows


def main() -> None:
    table = catalog().load_table("kappa.trips")
    arrow = table.scan(selected_fields=("vendor_id", "fare_amount", "trip_distance")).to_arrow()
    grouped = arrow.group_by("vendor_id").aggregate(
        [("fare_amount", "count"), ("fare_amount", "sum"), ("trip_distance", "mean")]
    )
    grouped = grouped.rename_columns(
        ["vendor_id", "trips", "revenue", "avg_distance"]
    )
    # DQ: the BI export requires a vendor key; quarantine null-key rows.
    import pyarrow.compute as pc
    grouped = grouped.filter(pc.is_valid(grouped["vendor_id"]))
    grouped = grouped.cast(
        pa.schema(
            [
                pa.field("vendor_id", pa.int32(), nullable=False),
                pa.field("trips", pa.int64(), nullable=False),
                pa.field("revenue", pa.float64(), nullable=True),
                pa.field("avg_distance", pa.float64(), nullable=True),
            ]
        )
    )
    grouped = grouped.sort_by("vendor_id")

    table = export_table()
    table.overwrite(grouped)
    trips_rows = publish_trips_snapshot()
    print(
        f"EXPORTS-OK rows={table.scan().to_arrow().num_rows} "
        f"trips={trips_rows} "
        f"vendors={grouped.column('vendor_id').to_pylist()} location={LOCATION}"
    )


if __name__ == "__main__":
    main()
