"""TLC trip seed loader (CNT-INGEST.CMP-SEEDLOADER).

Two modes:
  batch  — write a synthetic NYC-TLC-shaped parquet file for the Bronze load
  stream — produce trip events to Kafka `trips.raw` with the deterministic
           composite trip key (vendor_id, pickup_datetime, pickup_location_id)
           and preserved event time (DEC-DP-008)

Synthetic stand-in for the TLC public datasets: same schema shape, documented
in docs/data-domain.md. Real TLC parquet can be dropped in with --replay.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from datetime import datetime, timedelta

import pyarrow as pa
import pyarrow.parquet as pq

VENDORS = [1, 2, 4]  # TLC vendor ids
LOCATIONS = list(range(1, 266))  # TLC taxi zones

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
    start = datetime(2024, 5, 1, 0, 0, 0)
    trips = make_trips(count, start)
    table = pa.Table.from_pylist(trips, schema=SCHEMA)
    pq.write_table(table, path, compression="snappy")
    print(f"BATCH-OK rows={count} path={path}")


def stream(bootstrap: str, topic: str, count: int, rate: float) -> None:
    from confluent_kafka import Producer

    start = datetime(2024, 5, 1, 8, 0, 0)
    trips = make_trips(count, start)
    producer = Producer({"bootstrap.servers": bootstrap})
    delivered = 0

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
        producer.produce(topic, json.dumps(payload).encode(), callback=on_delivery)
        producer.poll(0)
        time.sleep(1.0 / rate)
    producer.flush(30)
    print(f"STREAM-OK produced={delivered}/{count} topic={topic}")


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
