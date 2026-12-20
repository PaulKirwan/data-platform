"""TLC trip loader and Bronze replay (CNT-INGEST.CMP-SEEDLOADER).

Modes:
  download — fetch a pinned public NYC TLC monthly parquet (retry with
             exponential backoff, byte count + SHA-256 verification) and cache
             it under /data/tlc (TLC_CACHE_DIR). ``--source synthetic`` is not
             used for download.
  batch    — normalize TLC rows into the platform trip schema and write the
             staging parquet for the Spark Bronze load. Default source is a
             pinned real TLC dataset; ``--source synthetic`` retains the
             deterministic stand-in for quick/offline tests.
  stream   — produce normalized real TLC trips (or the synthetic feed) to
             Kafka ``trips.raw`` with deterministic composite trip_key,
             registry validation and DLQ routing.
  replay   — read ``platform.bronze.trips`` from Unity Catalog Iceberg
             (PyIceberg REST + S3) and re-stream a selected pickup-time window
             onto Kafka (DEC-DP-010 hybrid replay). Requires a read-only UC
             token file (default /tokens/serving.token) and S3 access.

The TLC download catalog and pinned SHA-256 values live in
tlc_datasets.json. Normalization maps VendorID, tpep/lpep timestamps,
PULocationID/DOLocationID, passenger_count, trip_distance and fare_amount to
the checked-in trip-event contract; rows outside the dataset month or invalid
for the contract are dropped and counted.

@arch-rel: REL-TLC-INGEST-01
@arch-rel: REL-INGEST-LAKEHOUSE-03
@arch-rel: REL-INGEST-REGISTRY-01
@arch-rel: REL-INGEST-REGISTRY-02
@arch-rel: REL-INGEST-KAFKA-02
@arch-rel: REL-INGEST-TELEMETRY-01
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib import error, request

from jsonschema import Draft202012Validator

try:  # image layout: /app/telemetry.py
    from telemetry import emit_log, emit_metric, emit_trace, flush
except ImportError:  # repository checkout
    from alembic_platform.core.telemetry import emit_log, emit_metric, emit_trace, flush

VENDORS = [1, 2, 4]  # TLC vendor ids in the event contract
LOCATIONS = list(range(1, 266))  # TLC taxi zones
SCHEMA_PATH = Path(__file__).with_name("trip_event.schema.json")
DATASETS_PATH = Path(__file__).with_name("tlc_datasets.json")
REGISTRY_URL = os.environ.get("SCHEMA_REGISTRY_URL", "").rstrip("/")
REGISTRY_GROUP = os.environ.get("SCHEMA_REGISTRY_GROUP", "default")
REGISTRY_ARTIFACT = os.environ.get("SCHEMA_REGISTRY_ARTIFACT", "trip-event")

ARCH_ID = "SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER"


def trip_schema():
    """Lazy pyarrow schema so pure helpers import without pyarrow on the host."""
    import pyarrow as pa

    return pa.schema(
        [
            ("vendor_id", pa.int32()),
            ("pickup_datetime", pa.timestamp("us")),
            ("dropoff_datetime", pa.timestamp("us")),
            ("passenger_count", pa.int32()),
            ("trip_distance", pa.float64()),
            ("pickup_location_id", pa.int32()),
            ("dropoff_location_id", pa.int32()),
            ("fare_amount", pa.float64()),
            ("trip_key", pa.string()),
        ]
    )


def make_trips(count: int, start: datetime) -> list[dict[str, Any]]:
    """Deterministic synthetic TLC-shaped rows (opt-in --source synthetic)."""
    trips = []
    for i in range(count):
        pickup = start + timedelta(seconds=i * 60)
        dropoff = pickup + timedelta(minutes=random.randint(3, 45))
        trip = {
            "vendor_id": random.choice(VENDORS),
            "pickup_datetime": pickup,
            "dropoff_datetime": dropoff,
            "passenger_count": random.randint(1, 6),
            "trip_distance": round(random.uniform(0.3, 20.0), 2),
            "pickup_location_id": random.choice(LOCATIONS),
            "dropoff_location_id": random.choice(LOCATIONS),
            "fare_amount": round(random.uniform(3.0, 90.0), 2),
        }
        # Deterministic composite key (TLC records carry no unique id).
        trip["trip_key"] = (
            f"{trip['vendor_id']}-{pickup.isoformat()}-{trip['pickup_location_id']}"
        )
        trips.append(trip)
    return trips


def _naive_dt(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    return None


def parse_month_window(month: str) -> tuple[datetime, datetime]:
    """Return [start, end) datetimes for a YYYY-MM month."""
    parts = month.split("-")
    if len(parts) != 2:
        raise ValueError(f"month must be YYYY-MM, got {month!r}")
    year, mon = int(parts[0]), int(parts[1])
    if not 1 <= mon <= 12:
        raise ValueError(f"invalid month: {month!r}")
    start = datetime(year, mon, 1)
    end = datetime(year + 1, 1, 1) if mon == 12 else datetime(year, mon + 1, 1)
    return start, end


def normalise_tlc_row(
    raw: dict[str, Any],
    month_start: datetime | None,
    month_end: datetime | None,
) -> dict[str, Any] | None:
    """Normalize one TLC-shaped row to the trip-event contract, or drop it."""
    pickup = _naive_dt(raw.get("pickup_datetime"))
    dropoff = _naive_dt(raw.get("dropoff_datetime"))
    if pickup is None or dropoff is None or dropoff < pickup:
        return None
    if month_start is not None and pickup < month_start:
        return None
    if month_end is not None and pickup >= month_end:
        return None
    try:
        vendor_id = int(raw["vendor_id"])
        pickup_location = int(raw["pickup_location_id"])
        dropoff_location = int(raw["dropoff_location_id"])
        passenger_value = raw.get("passenger_count")
        passenger = 0 if passenger_value is None else int(passenger_value)
        distance = float(raw["trip_distance"])
        fare = float(raw["fare_amount"])
    except (KeyError, TypeError, ValueError):
        return None
    if vendor_id not in VENDORS:
        return None
    if not (1 <= pickup_location <= 265 and 1 <= dropoff_location <= 265):
        return None
    if not (0 <= passenger <= 9):
        return None
    if not math.isfinite(distance) or distance < 0:
        return None
    if not math.isfinite(fare):
        return None
    return {
        "vendor_id": vendor_id,
        "pickup_datetime": pickup,
        "dropoff_datetime": dropoff,
        "passenger_count": passenger,
        "trip_distance": distance,
        "pickup_location_id": pickup_location,
        "dropoff_location_id": dropoff_location,
        "fare_amount": fare,
        "trip_key": f"{vendor_id}-{pickup.isoformat()}-{pickup_location}",
    }


def _sort_key(trip: dict[str, Any]) -> tuple:
    return (
        trip["pickup_datetime"],
        trip["trip_key"],
        trip["dropoff_datetime"],
        trip["fare_amount"],
        trip["trip_distance"],
    )


def read_tlc_parquet(path: str | Path, month: str) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Read and normalize a TLC monthly parquet, returning rows and stats."""
    import pyarrow.parquet as pq

    month_start, month_end = parse_month_window(month)
    parquet = pq.ParquetFile(str(path))
    names = set(parquet.schema_arrow.names)
    if "tpep_pickup_datetime" in names:
        pickup_col, dropoff_col = "tpep_pickup_datetime", "tpep_dropoff_datetime"
    elif "lpep_pickup_datetime" in names:
        pickup_col, dropoff_col = "lpep_pickup_datetime", "lpep_dropoff_datetime"
    else:
        raise RuntimeError("unsupported TLC parquet: no pickup datetime column")
    required = [
        "VendorID",
        pickup_col,
        dropoff_col,
        "passenger_count",
        "trip_distance",
        "PULocationID",
        "DOLocationID",
        "fare_amount",
    ]
    missing = [name for name in required if name not in names]
    if missing:
        raise RuntimeError(f"TLC parquet missing columns: {missing}")

    trips: list[dict[str, Any]] = []
    for batch in parquet.iter_batches(batch_size=100_000, columns=required):
        columns = {
            name: batch.column(index).to_pylist()
            for index, name in enumerate(batch.schema.names)
        }
        for index in range(batch.num_rows):
            raw = {
                "vendor_id": columns["VendorID"][index],
                "pickup_datetime": columns[pickup_col][index],
                "dropoff_datetime": columns[dropoff_col][index],
                "passenger_count": columns["passenger_count"][index],
                "trip_distance": columns["trip_distance"][index],
                "pickup_location_id": columns["PULocationID"][index],
                "dropoff_location_id": columns["DOLocationID"][index],
                "fare_amount": columns["fare_amount"][index],
            }
            trip = normalise_tlc_row(raw, month_start, month_end)
            if trip is not None:
                trips.append(trip)
    trips.sort(key=_sort_key)
    source_rows = parquet.metadata.num_rows
    return trips, {
        "source_rows": source_rows,
        "rows": len(trips),
        "filtered": source_rows - len(trips),
    }


def load_dataset_catalog(path: str | Path | None = None) -> dict[tuple[str, str], dict[str, Any]]:
    catalog_path = Path(path or os.environ.get("TLC_DATASET_CATALOG", DATASETS_PATH))
    payload = json.loads(catalog_path.read_text())
    entries = {}
    for entry in payload.get("datasets", []):
        entries[(entry["dataset"], entry["month"])] = entry
    return entries


def dataset_entry(
    dataset: str, month: str, catalog_path: str | Path | None = None
) -> dict[str, Any]:
    entries = load_dataset_catalog(catalog_path)
    try:
        return entries[(dataset, month)]
    except KeyError as exc:
        supported = ", ".join(f"{name}/{mon}" for name, mon in sorted(entries))
        raise RuntimeError(
            f"unsupported TLC dataset {dataset}/{month}; pinned: {supported}"
        ) from exc


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download_once(url: str, destination: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    req = request.Request(
        url,
        headers={"User-Agent": "data-platform-ingest/1.0"},
        method="GET",
    )
    with request.urlopen(req, timeout=60) as response, destination.open("wb") as out:
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
            out.write(chunk)
    return digest.hexdigest(), size


def download_dataset(
    dataset: str,
    month: str,
    cache_dir: str | Path | None = None,
    *,
    attempts: int = 4,
    base_delay: float = 0.5,
) -> Path:
    """Download a pinned TLC dataset with retry/backoff and checksum verify."""
    entry = dataset_entry(dataset, month)
    cache = Path(cache_dir or os.environ.get("TLC_CACHE_DIR", "/data/tlc"))
    cache.mkdir(parents=True, exist_ok=True)
    destination = cache / entry["filename"]
    expected_sha = str(entry["sha256"]).lower()
    expected_bytes = int(entry["bytes"]) if entry.get("bytes") is not None else None

    if destination.is_file():
        actual = sha256_file(destination)
        if actual == expected_sha:
            print(
                f"TLC-DOWNLOAD-OK dataset={dataset} month={month} "
                f"bytes={destination.stat().st_size} sha256={actual} "
                f"cached=true path={destination}",
                flush=True,
            )
            return destination
        emit_log(
            "ingest", ARCH_ID, "TLC cache checksum mismatch; re-downloading",
            severity="WARN",
            attributes={"dataset": dataset, "month": month, "sha256": actual},
        )
        destination.unlink()

    temporary = destination.with_suffix(destination.suffix + ".part")
    started = time.time_ns()
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            actual, size = _download_once(entry["url"], temporary)
            if expected_bytes is not None and size != expected_bytes:
                raise RuntimeError(
                    f"size mismatch: expected {expected_bytes}, got {size}"
                )
            if actual != expected_sha:
                raise RuntimeError(
                    f"sha256 mismatch: expected {expected_sha}, got {actual}"
                )
            os.replace(temporary, destination)
            duration_ms = (time.time_ns() - started) / 1_000_000
            emit_metric(
                "ingest", ARCH_ID, "ingest.tlc.downloaded.bytes", size,
                unit="By", attributes={"dataset": dataset, "month": month,
                                       "status": "downloaded"},
            )
            emit_log(
                "ingest", ARCH_ID, "TLC dataset downloaded",
                attributes={"dataset": dataset, "month": month,
                            "bytes": size, "sha256": actual,
                            "attempt": attempt},
            )
            emit_trace(
                "ingest", ARCH_ID, "download_tlc_dataset", start_ns=started,
                end_ns=time.time_ns(),
                attributes={"dataset": dataset, "month": month,
                            "bytes": size, "status": "ok"},
            )
            flush(3.0)
            print(
                f"TLC-DOWNLOAD-OK dataset={dataset} month={month} bytes={size} "
                f"sha256={actual} cached=false path={destination}",
                flush=True,
            )
            return destination
        except Exception as exc:  # noqa: BLE001 - retry transport/checksum failures
            last_error = exc
            try:
                temporary.unlink()
            except OSError:
                pass
            if attempt < attempts:
                delay = base_delay * (2 ** (attempt - 1))
                emit_log(
                    "ingest", ARCH_ID, "TLC download attempt failed; retrying",
                    severity="WARN",
                    attributes={"dataset": dataset, "month": month,
                                "attempt": attempt, "delay_s": delay,
                                "error": str(exc)[:300]},
                )
                time.sleep(delay)
    emit_metric(
        "ingest", ARCH_ID, "ingest.tlc.download.failed", 1,
        attributes={"dataset": dataset, "month": month},
    )
    raise RuntimeError(
        f"failed to download {entry['url']} after {attempts} attempts: {last_error}"
    )


def tlc_trips(
    dataset: str,
    month: str,
    cache_dir: str | Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int], Path]:
    path = download_dataset(dataset, month, cache_dir)
    trips, stats = read_tlc_parquet(path, month)
    return trips, stats, path


def _limit_trips(
    trips: list[dict[str, Any]], count: int | None, *, default_all: bool
) -> list[dict[str, Any]]:
    if count is None:
        return trips if default_all else trips[:1000]
    if count <= 0:
        return trips
    return trips[:count]


def _attrs_text(attrs: dict[str, Any]) -> str:
    parts = []
    for key in sorted(attrs):
        value = attrs[key]
        if value is None or value == "":
            continue
        parts.append(f"{key}={value}")
    return (" " + " ".join(parts)) if parts else ""


def write_batch_file(
    path: str | Path,
    trips: Iterable[dict[str, Any]],
    *,
    source_attrs: dict[str, Any] | None = None,
) -> int:
    import pyarrow as pa
    import pyarrow.parquet as pq

    rows = list(trips)
    started = time.time_ns()
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows, schema=trip_schema())
    pq.write_table(table, str(destination), compression="snappy")
    attrs = {"rows": len(rows), "path": str(destination), **(source_attrs or {})}
    emit_metric(
        "ingest", ARCH_ID, "ingest.batch.rows", len(rows),
        attributes={"mode": "batch", **(source_attrs or {})},
    )
    emit_log("ingest", ARCH_ID, "batch written", attributes=attrs)
    emit_trace(
        "ingest", ARCH_ID, "write_batch", start_ns=started,
        end_ns=time.time_ns(), attributes=attrs,
    )
    flush(3.0)
    print(f"BATCH-OK rows={len(rows)} path={destination}{_attrs_text(source_attrs or {})}")
    return len(rows)


def local_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text())


def _registry_request(method: str, path: str, body=None, headers=None):
    payload = json.dumps(body).encode() if body is not None else None
    req = request.Request(
        f"{REGISTRY_URL}/apis/registry/v2{path}",
        data=payload,
        method=method,
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    with request.urlopen(req, timeout=15) as response:
        return response.status, response.read()


def ensure_registry_schema() -> dict:
    """Register the trip schema if absent and require the registry copy to match.

    Validation is fail-closed when SCHEMA_REGISTRY_URL is set: the producer
    refuses to start if the registry is unavailable or the schema drifted.
    """
    local = local_schema()
    Draft202012Validator.check_schema(local)
    try:
        _, body = _registry_request(
            "GET", f"/groups/{REGISTRY_GROUP}/artifacts/{REGISTRY_ARTIFACT}"
        )
        remote = json.loads(body)
    except error.HTTPError as exc:
        if exc.code != 404:
            raise
        _registry_request(
            "POST",
            f"/groups/{REGISTRY_GROUP}/artifacts",
            local,
            {"X-Registry-ArtifactId": REGISTRY_ARTIFACT},
        )
        remote = local
    if remote != local:
        raise RuntimeError(
            f"registry schema {REGISTRY_ARTIFACT} differs from {SCHEMA_PATH}"
        )
    try:
        _registry_request(
            "POST",
            f"/groups/{REGISTRY_GROUP}/artifacts/{REGISTRY_ARTIFACT}/rules",
            {"type": "COMPATIBILITY", "config": "BACKWARD"},
        )
    except error.HTTPError as exc:
        if exc.code != 409:
            raise
    return remote


def event_payload(trip: dict[str, Any]) -> dict[str, Any]:
    """Convert a normalized trip row into the JSON trip-event contract."""
    pickup = _naive_dt(trip["pickup_datetime"])
    dropoff = _naive_dt(trip["dropoff_datetime"])
    return {
        "vendor_id": int(trip["vendor_id"]),
        "pickup_datetime": pickup.isoformat() if pickup else str(trip["pickup_datetime"]),
        "dropoff_datetime": dropoff.isoformat() if dropoff else str(trip["dropoff_datetime"]),
        "passenger_count": int(trip["passenger_count"]),
        "trip_distance": float(trip["trip_distance"]),
        "pickup_location_id": int(trip["pickup_location_id"]),
        "dropoff_location_id": int(trip["dropoff_location_id"]),
        "fare_amount": float(trip["fare_amount"]),
        "trip_key": str(trip["trip_key"]),
    }


def produce_trips(
    trips: list[dict[str, Any]],
    bootstrap: str,
    topic: str,
    rate: float,
    *,
    marker: str = "STREAM",
    kind: str = "stream",
    extra_attrs: dict[str, Any] | None = None,
) -> tuple[int, int]:
    from confluent_kafka import Producer

    started = time.time_ns()
    schema = ensure_registry_schema() if REGISTRY_URL else local_schema()
    validator = Draft202012Validator(schema)
    producer = Producer({"bootstrap.servers": bootstrap})
    delivered = 0
    rejected = 0
    delivery_failed = 0
    extra = extra_attrs or {}

    def on_delivery(err, _msg):
        nonlocal delivered, delivery_failed
        if err is None:
            delivered += 1
        else:
            delivery_failed += 1

    for trip in trips:
        payload = event_payload(trip)
        errors = sorted(validator.iter_errors(payload), key=lambda e: list(e.path))
        if errors:
            rejected += 1
            producer.produce(
                "trips.dlq",
                json.dumps(
                    {"payload": payload, "reason": errors[0].message}
                ).encode(),
            )
            producer.poll(0)
            continue
        producer.produce(topic, json.dumps(payload).encode(), callback=on_delivery)
        producer.poll(0)
        if rate and rate > 0:
            time.sleep(1.0 / rate)
    remaining = producer.flush(30)
    if remaining:
        delivery_failed += remaining

    metric_name = "ingest.replay.produced" if kind == "replay" else "ingest.stream.produced"
    log_body = "bronze replay produced" if kind == "replay" else "stream produced"
    attrs = {"mode": kind, "produced": delivered, "rejected": rejected,
             "delivery_failed": delivery_failed, "topic": topic, **extra}
    emit_metric("ingest", ARCH_ID, metric_name, delivered, attributes=attrs)
    emit_log("ingest", ARCH_ID, log_body, attributes=attrs,
             severity="ERROR" if delivery_failed else "INFO")
    emit_trace(
        "ingest", ARCH_ID, kind, start_ns=started,
        end_ns=time.time_ns(), attributes=attrs,
        status="ERROR" if delivery_failed else "OK",
    )
    flush(3.0)
    if delivery_failed:
        emit_metric("ingest", ARCH_ID, "ingest.stream.delivery_failed",
                    delivery_failed, attributes=attrs)
        raise RuntimeError(
            f"{delivery_failed} Kafka deliveries failed for topic {topic}"
        )
    print(
        f"{marker}-OK produced={delivered}/{len(trips)} rejected={rejected} "
        f"topic={topic}{_attrs_text(extra)}",
        flush=True,
    )
    return delivered, rejected


def _uc_token() -> str:
    static = os.environ.get("UC_TOKEN")
    if static:
        return static
    path = Path(os.environ.get("UC_TOKEN_FILE", "/tokens/serving.token"))
    try:
        token = path.read_text().strip()
    except OSError as exc:
        raise RuntimeError(
            f"cannot read UC token file {path}; mount data/uc-tokens and set "
            "UC_TOKEN_FILE for Bronze replay"
        ) from exc
    if not token:
        raise RuntimeError(f"UC token file {path} is empty")
    return token


def read_bronze_window(
    from_time: datetime | None = None,
    to_time: datetime | None = None,
) -> list[dict[str, Any]]:
    """Read Bronze trips from Iceberg via UC REST and filter pickup window."""
    from pyiceberg.catalog import load_catalog

    catalog_name = os.environ.get("UC_CATALOG", "platform")
    catalog = load_catalog(
        catalog_name,
        **{
            "type": "rest",
            "uri": os.environ.get(
                "ICEBERG_URI",
                "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
            ),
            "warehouse": catalog_name,
            "token": _uc_token(),
            "s3.endpoint": os.environ.get("S3_ENDPOINT", "http://lakehouse:9000"),
            "s3.path-style-access": "true",
            "s3.access-key-id": os.environ.get("LAKEHOUSE_ROOT_USER", ""),
            "s3.secret-access-key": os.environ.get("LAKEHOUSE_ROOT_PASSWORD", ""),
            "s3.region": os.environ.get("AWS_REGION", "us-east-1"),
        },
    )
    table = catalog.load_table("bronze.trips")
    arrow = table.scan().to_arrow()
    rows: list[dict[str, Any]] = []
    for record in arrow.to_pylist():
        trip = normalise_tlc_row(record, from_time, to_time)
        if trip is not None:
            rows.append(trip)
    rows.sort(key=_sort_key)
    return rows


def parse_cli_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode", choices=["batch", "stream", "download", "replay"], required=True
    )
    parser.add_argument(
        "--source", choices=["tlc", "synthetic"], default="tlc",
        help="real pinned TLC dataset (default) or synthetic stand-in",
    )
    parser.add_argument("--dataset", choices=["green", "yellow"], default="green")
    parser.add_argument("--month", default="2024-05")
    parser.add_argument(
        "--count", type=int, default=None,
        help="rows to emit; 0 = all; default all for batch/download, 1000 for stream/replay",
    )
    parser.add_argument("--rate", type=float, default=50.0, help="events/sec")
    parser.add_argument("--bootstrap", default="kafka:9092")
    parser.add_argument("--topic", default="trips.raw")
    parser.add_argument("--out", default="/data/bronze-trips.parquet")
    parser.add_argument(
        "--cache-dir", default=os.environ.get("TLC_CACHE_DIR", "/data/tlc")
    )
    parser.add_argument(
        "--from-time", default=None,
        help="Bronze replay window start (inclusive), ISO-8601 pickup wall time",
    )
    parser.add_argument(
        "--to-time", default=None,
        help="Bronze replay window end (exclusive), ISO-8601 pickup wall time",
    )
    args = parser.parse_args()

    if args.mode == "download":
        download_dataset(args.dataset, args.month, args.cache_dir)
        return

    if args.mode == "batch":
        if args.source == "synthetic":
            count = args.count if args.count is not None else 1000
            trips = make_trips(count, datetime(2024, 5, 1, 0, 0, 0))
            write_batch_file(args.out, trips, source_attrs={"source": "synthetic"})
            return
        trips, stats, _ = tlc_trips(args.dataset, args.month, args.cache_dir)
        selected = _limit_trips(trips, args.count, default_all=True)
        write_batch_file(
            args.out,
            selected,
            source_attrs={
                "source": "tlc",
                "dataset": args.dataset,
                "month": args.month,
                "source_rows": stats["source_rows"],
                "filtered": stats["filtered"],
            },
        )
        return

    if args.mode == "stream":
        if args.source == "synthetic":
            count = args.count if args.count is not None else 1000
            trips = make_trips(count, datetime(2024, 5, 1, 8, 0, 0))
            produce_trips(
                trips, args.bootstrap, args.topic, args.rate,
                marker="STREAM", kind="stream",
                extra_attrs={"source": "synthetic"},
            )
            return
        trips, stats, _ = tlc_trips(args.dataset, args.month, args.cache_dir)
        selected = _limit_trips(trips, args.count, default_all=False)
        produce_trips(
            selected, args.bootstrap, args.topic, args.rate,
            marker="STREAM", kind="stream",
            extra_attrs={"source": "tlc", "dataset": args.dataset,
                         "month": args.month, "rows_matched": stats["rows"]},
        )
        return

    if args.mode == "replay":
        from_time = parse_cli_datetime(args.from_time)
        to_time = parse_cli_datetime(args.to_time)
        if from_time and to_time and from_time >= to_time:
            raise SystemExit("--from-time must be before --to-time")
        matched = read_bronze_window(from_time, to_time)
        selected = _limit_trips(matched, args.count, default_all=False)
        produce_trips(
            selected, args.bootstrap, args.topic, args.rate,
            marker="REPLAY", kind="replay",
            extra_attrs={
                "source": "bronze",
                "rows_matched": len(matched),
                "window_from": from_time.isoformat() if from_time else "",
                "window_to": to_time.isoformat() if to_time else "",
            },
        )
        return


if __name__ == "__main__":
    main()
