"""Event-driven applications (CNT-EVENTAPPS.CMP-CONSUMER / CMP-NOTIFY).

--mode trips:   consume trips.raw, emit per-vendor counts to trips.processed
--mode alerts:  consume the alerts topic, route notifications to the sink
                (bind-mounted file in the reference phase, DEC-DP-014)

ArchID = "SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER"
ArchID = "SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-NOTIFY"
@arch-rel: REL-EVENTAPPS-TELEMETRY-01
"""
from __future__ import annotations

import argparse
import json
import os
import time
from collections import Counter
from pathlib import Path

from confluent_kafka import Consumer, Producer

from alembic_platform.core.telemetry import emit_log, emit_metric, emit_trace, flush

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092")
ALERT_SINK = os.environ.get("ALERT_SINK", "/data/alerts/notifications.log")
ARCH_ID = "SYS-DATA-PLATFORM.CNT-EVENTAPPS"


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
    started = time.time_ns()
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
    events = sum(counts.values())
    emit_metric("eventapps", ARCH_ID, "eventapps.trips.count", events,
                attributes={"mode": "trips", "vendors": len(counts)})
    emit_log("eventapps", ARCH_ID, "trips processed",
             attributes={"vendors": len(counts), "events": events})
    emit_trace("eventapps", ARCH_ID, "run_trips", start_ns=started,
               end_ns=time.time_ns(),
               attributes={"vendors": len(counts), "events": events})
    flush(3.0)
    print(f"EVENTAPP-TRIPS-OK vendors={len(counts)} events={events}")


def run_alerts(seconds: int) -> None:
    started = time.time_ns()
    Path(ALERT_SINK).parent.mkdir(parents=True, exist_ok=True)
    routed = 0
    with open(ALERT_SINK, "a") as sink:
        for value in consume("alerts", "eventapp-alerts", seconds):
            sink.write(value.decode(errors="replace") + "\n")
            routed += 1
    emit_metric("eventapps", ARCH_ID, "eventapps.alerts.routed", routed,
                attributes={"mode": "alerts"})
    emit_log("eventapps", ARCH_ID, "alerts routed",
             attributes={"routed": routed, "sink": ALERT_SINK})
    emit_trace("eventapps", ARCH_ID, "run_alerts", start_ns=started,
               end_ns=time.time_ns(), attributes={"routed": routed})
    flush(3.0)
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
