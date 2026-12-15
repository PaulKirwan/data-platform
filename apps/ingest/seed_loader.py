"""TLC trip seed loader (CNT-INGEST.CMP-SEEDLOADER).

Two modes:
  batch  — write a synthetic NYC-TLC-shaped parquet file for the Bronze load
  stream — produce trip events to Kafka `trips.raw` with the deterministic
           composite trip key (vendor_id, pickup_datetime, pickup_location_id)
           and preserved event time (DEC-DP-008)

Synthetic stand-in for the TLC public datasets: same schema shape, documented
in docs/data-domain.md. Real TLC parquet can be dropped in with --replay.

@arch-rel: REL-INGEST-REGISTRY-01
@arch-rel: REL-INGEST-REGISTRY-02
@arch-rel: REL-INGEST-KAFKA-02
@arch-rel: REL-INGEST-TELEMETRY-01
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib import error, request

import pyarrow as pa
import pyarrow.parquet as pq
from jsonschema import Draft202012Validator

try:  # image layout: /app/telemetry.py
    from telemetry import emit_log, emit_metric, emit_trace, flush
except ImportError:  # repository checkout
    from apps.telemetry import emit_log, emit_metric, emit_trace, flush

VENDORS = [1, 2, 4]  # TLC vendor ids
LOCATIONS = list(range(1, 266))  # TLC taxi zones
SCHEMA_PATH = Path(__file__).with_name("trip_event.schema.json")
REGISTRY_URL = os.environ.get("SCHEMA_REGISTRY_URL", "").rstrip("/")
REGISTRY_GROUP = os.environ.get("SCHEMA_REGISTRY_GROUP", "default")
REGISTRY_ARTIFACT = os.environ.get("SCHEMA_REGISTRY_ARTIFACT", "trip-event")

ARCH_ID = "SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER"

SCHEMA = pa.schema(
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


def make_trips(count: int, start: datetime):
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


def write_batch(path: str, count: int) -> None:
    started = time.time_ns()
    start = datetime(2024, 5, 1, 0, 0, 0)
    trips = make_trips(count, start)
    table = pa.Table.from_pylist(trips, schema=SCHEMA)
    pq.write_table(table, path, compression="snappy")
    emit_metric("ingest", ARCH_ID, "ingest.batch.rows", count,
                attributes={"mode": "batch"})
    emit_log("ingest", ARCH_ID, "batch written",
             attributes={"rows": count, "path": path})
    emit_trace("ingest", ARCH_ID, "write_batch", start_ns=started,
               end_ns=time.time_ns(), attributes={"rows": count})
    flush(3.0)
    print(f"BATCH-OK rows={count} path={path}")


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


def stream(bootstrap: str, topic: str, count: int, rate: float) -> None:
    from confluent_kafka import Producer

    started = time.time_ns()
    schema = ensure_registry_schema() if REGISTRY_URL else local_schema()
    validator = Draft202012Validator(schema)
    start = datetime(2024, 5, 1, 8, 0, 0)
    trips = make_trips(count, start)
    producer = Producer({"bootstrap.servers": bootstrap})
    delivered = 0
    rejected = 0

    def on_delivery(err, _msg):
        nonlocal delivered
        if err is None:
            delivered += 1

    for trip in trips:
        payload = {
            **trip,
            "pickup_datetime": trip["pickup_datetime"].isoformat(),
            "dropoff_datetime": trip["dropoff_datetime"].isoformat(),
        }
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
        time.sleep(1.0 / rate)
    producer.flush(30)
    emit_metric("ingest", ARCH_ID, "ingest.stream.produced", delivered,
                attributes={"mode": "stream", "rejected": rejected})
    emit_log("ingest", ARCH_ID, "stream produced",
             attributes={"produced": delivered, "rejected": rejected,
                         "topic": topic})
    emit_trace("ingest", ARCH_ID, "stream", start_ns=started,
               end_ns=time.time_ns(),
               attributes={"produced": delivered, "rejected": rejected})
    flush(3.0)
    print(
        f"STREAM-OK produced={delivered}/{count} rejected={rejected} topic={topic}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["batch", "stream"], required=True)
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--rate", type=float, default=50.0, help="events/sec")
    parser.add_argument("--bootstrap", default="kafka:9092")
    parser.add_argument("--topic", default="trips.raw")
    parser.add_argument("--out", default="/data/bronze-trips.parquet")
    args = parser.parse_args()
    if args.mode == "batch":
        write_batch(args.out, args.count)
    else:
        stream(args.bootstrap, args.topic, args.count, args.rate)


if __name__ == "__main__":
    main()
