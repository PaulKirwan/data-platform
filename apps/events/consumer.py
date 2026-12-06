"""Event-driven applications (CNT-EVENTAPPS.CMP-CONSUMER / CMP-NOTIFY).

--mode trips:   consume trips.raw, emit per-vendor counts to trips.processed
--mode alerts:  consume the alerts topic, route notifications to the sink
                (bind-mounted file in the reference phase, DEC-DP-014)

ArchID = "SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER"
ArchID = "SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-NOTIFY"
"""
from __future__ import annotations

import argparse
import json
import os
import time
from collections import Counter
from pathlib import Path

from confluent_kafka import Consumer, Producer

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092")
ALERT_SINK = os.environ.get("ALERT_SINK", "/data/alerts/notifications.log")


def consume(topic: str, group: str, seconds: int):
    consumer = Consumer(
        {
            "bootstrap.servers": BOOTSTRAP,
            "group.id": group,
            "auto.offset.reset": "earliest",
        }
    )
    consumer.subscribe([topic])
    deadline = time.time() + seconds
    while time.time() < deadline:
        msg = consumer.poll(1.0)
        if msg is None or msg.error():
            continue
        yield msg.value()
    consumer.close()


def run_trips(seconds: int) -> None:
    producer = Producer({"bootstrap.servers": BOOTSTRAP})
    counts: Counter = Counter()
    for value in consume("trips.raw", "eventapp-trips", seconds):
        try:
            trip = json.loads(value)
        except json.JSONDecodeError:
            continue
        counts[trip.get("vendor_id")] += 1
    for vendor, count in counts.items():
        producer.produce(
            "trips.processed",
            json.dumps({"vendor_id": vendor, "trips": count}).encode(),
        )
    producer.flush(15)
    print(f"EVENTAPP-TRIPS-OK vendors={len(counts)} events={sum(counts.values())}")


def run_alerts(seconds: int) -> None:
    Path(ALERT_SINK).parent.mkdir(parents=True, exist_ok=True)
    routed = 0
    with open(ALERT_SINK, "a") as sink:
        for value in consume("alerts", "eventapp-alerts", seconds):
            sink.write(value.decode(errors="replace") + "\n")
            routed += 1
    print(f"EVENTAPP-ALERTS-OK routed={routed} sink={ALERT_SINK}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["trips", "alerts"], required=True)
    parser.add_argument("--seconds", type=int, default=20)
    args = parser.parse_args()
    if args.mode == "trips":
        run_trips(args.seconds)
    else:
        run_alerts(args.seconds)


if __name__ == "__main__":
    main()
