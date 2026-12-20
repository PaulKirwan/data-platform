"""Dead-letter consumer (CNT-INGEST.CMP-DLQ) — consumes trips.dlq, writes
quarantine records to Iceberg through PyIceberg/UC (DEC-DP-008), and prints
the quarantine row count.

ArchID = "SYS-DATA-PLATFORM.CNT-INGEST.CMP-DLQ"
@arch-rel: REL-INGEST-TELEMETRY-01
"""
from __future__ import annotations

import os
import time

from confluent_kafka import Consumer
from pyiceberg.catalog import load_catalog

from alembic_platform.compute.pipelines.uc_auth import uc_token
from alembic_platform.core.telemetry import emit_audit, emit_log, emit_metric, emit_trace, flush

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092")
CATALOG = os.environ.get("UC_CATALOG", "platform")
ARCH_ID = "SYS-DATA-PLATFORM.CNT-INGEST.CMP-DLQ"


def get_catalog():
    return load_catalog(
        CATALOG,
        **{
            "type": "rest",
            "uri": os.environ.get(
                "ICEBERG_URI",
                "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
            ),
            "warehouse": CATALOG,
            "token": uc_token(),
            "s3.endpoint": os.environ.get("S3_ENDPOINT", "http://lakehouse:9000"),
            "s3.path-style-access": "true",
            "s3.access-key-id": os.environ.get("LAKEHOUSE_ROOT_USER", ""),
            "s3.secret-access-key": os.environ.get("LAKEHOUSE_ROOT_PASSWORD", ""),
            "s3.region": os.environ.get("AWS_REGION", "us-east-1"),
        },
    )


def main() -> None:
    started = time.time_ns()
    consumer = Consumer(
        {
            "bootstrap.servers": BOOTSTRAP,
            "group.id": "dlq-consumer",
            "auto.offset.reset": "earliest",
        }
    )
    consumer.subscribe(["trips.dlq"])
    records = []
    deadline = time.time() + 15
    while time.time() < deadline:
        msg = consumer.poll(1.0)
        if msg is None or msg.error():
            continue
        records.append(
            {
                "payload": msg.value().decode(errors="replace"),
                "reason": "schema or payload validation failure",
            }
        )
    consumer.close()

    import pyarrow as pa

    catalog = get_catalog()
    try:
        catalog.create_namespace_if_not_exists("quarantine")
    except Exception:  # noqa: BLE001 - namespace may exist
        pass
    try:
        table = catalog.load_table("quarantine.trips")
    except Exception:  # noqa: BLE001
        table = catalog.create_table(
            "quarantine.trips",
            schema=pa.schema(
                [("payload", pa.string()), ("reason", pa.string())]
            ),
        )
    if records:
        table.append(pa.Table.from_pylist(records))
    total = len(table.scan().to_arrow())
    emit_metric("ingest", ARCH_ID, "ingest.dlq.quarantined", len(records),
                attributes={"total": total})
    emit_log("ingest", ARCH_ID, "dlq consumed",
             attributes={"quarantined": len(records), "total": total})
    emit_audit("ingest", ARCH_ID, "quarantine.append",
               attributes={"quarantined": len(records), "table": "quarantine.trips"})
    emit_trace("ingest", ARCH_ID, "dlq_consume", start_ns=started,
               end_ns=time.time_ns(),
               attributes={"quarantined": len(records), "total": total})
    flush(3.0)
    print(f"DLQ-OK quarantined_now={len(records)} total={total}")


if __name__ == "__main__":
    main()
