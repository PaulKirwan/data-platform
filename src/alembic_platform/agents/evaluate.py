"""Agent evaluation harness (CNT-AGENTS.CMP-EVAL).

Consumes the monitoring findings that the monitor actually publishes on the
Kafka ``alerts`` topic, reads telemetry evidence from the Unity Catalog
Iceberg ``obs.audit`` table with the read-only ``svc-agents`` identity, and
scores the findings against recorded incidents in ``incidents.json``.

ArchID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-EVAL"
@arch-rel: REL-AGENTS-KAFKA-02
@arch-rel: REL-AGENTS-UC-01
"""
from __future__ import annotations

import argparse
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

from alembic_platform.compute.pipelines.uc_auth import get_uc_token
from alembic_platform.core.telemetry import emit_audit, emit_log, emit_metric, emit_trace, flush

ARCH_ID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-EVAL"
INCIDENTS_FILE = Path(__file__).with_name("incidents.json")
KAFKA = os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092")
ALERTS_TOPIC = os.environ.get("ALERT_TOPIC", "alerts")
AGENT_TOKEN_FILE = os.environ.get("AGENT_UC_TOKEN_FILE", "/tokens/agents.token")


def load_incidents(path: str | Path | None = None) -> dict[str, dict[str, Any]]:
    source = Path(path) if path else INCIDENTS_FILE
    data = json.loads(source.read_text(encoding="utf-8"))
    return {item["id"]: item for item in data.get("incidents", [])}


def evaluate_findings(
    findings: list[dict[str, Any]], expected_failures: list[str]
) -> dict[str, Any]:
    raised = {
        str(item.get("check"))
        for item in findings
        if str(item.get("status", "")).upper() == "FAIL"
    }
    expected = set(expected_failures)
    return {
        "expected": sorted(expected),
        "raised": sorted(raised),
        "true_positives": sorted(raised & expected),
        "false_positives": sorted(raised - expected),
        "false_negatives": sorted(expected - raised),
        "score": round(
            len(raised & expected) / len(expected) if expected else 1.0, 3
        ),
    }


def consume_latest_monitor_findings(
    topic: str = ALERTS_TOPIC,
    timeout: float = 10.0,
    idle_seconds: float = 1.5,
) -> dict[str, Any]:
    """Read the latest monitor publication from Kafka ``alerts``."""
    from confluent_kafka import Consumer

    consumer = Consumer(
        {
            "bootstrap.servers": KAFKA,
            "group.id": f"agent-eval-{uuid.uuid4().hex[:10]}",
            "auto.offset.reset": "earliest",
        }
    )
    consumer.subscribe([topic])
    deadline = time.time() + timeout
    last_payload: dict[str, Any] | None = None
    last_message_at = time.time()
    try:
        while time.time() < deadline:
            message = consumer.poll(0.5)
            if message is None or message.error():
                if last_payload is not None and time.time() - last_message_at > idle_seconds:
                    break
                continue
            last_message_at = time.time()
            try:
                payload = json.loads(message.value())
            except (TypeError, json.JSONDecodeError):
                continue
            if payload.get("agent") == "monitor" and isinstance(
                payload.get("findings"), list
            ):
                last_payload = payload
            if last_payload is not None and time.time() - last_message_at > idle_seconds:
                break
    finally:
        consumer.close()
    if last_payload is None:
        raise RuntimeError(f"no monitor findings found on topic {topic!r}")
    return last_payload


def read_telemetry(limit: int = 20) -> dict[str, Any]:
    """Read recent telemetry audit evidence from UC Iceberg as svc-agents."""
    from pyiceberg.catalog import load_catalog

    token = get_uc_token(token_file=AGENT_TOKEN_FILE)
    if not token:
        raise RuntimeError(f"no agent UC token at {AGENT_TOKEN_FILE}")
    catalog = load_catalog(
        "platform",
        **{
            "type": "rest",
            "uri": os.environ.get(
                "ICEBERG_URI",
                "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
            ),
            "warehouse": "platform",
            "token": token,
            "s3.endpoint": os.environ.get("S3_ENDPOINT", "http://lakehouse:9000"),
            "s3.path-style-access": "true",
            "s3.access-key-id": os.environ.get("LAKEHOUSE_ROOT_USER", ""),
            "s3.secret-access-key": os.environ.get("LAKEHOUSE_ROOT_PASSWORD", ""),
            "s3.region": os.environ.get("AWS_REGION", "us-east-1"),
        },
    )
    table = catalog.load_table("obs.audit")
    try:
        rows = table.scan(limit=limit).to_arrow().to_pylist()
    except TypeError:
        rows = table.scan().to_arrow().to_pylist()[:limit]
    return {
        "table": "obs.audit",
        "principal": "svc-agents",
        "sample_rows": len(rows),
        "sample": rows[:limit],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--incident", default="INC-HEALTHY-01")
    parser.add_argument("--incidents", default="")
    parser.add_argument("--topic", default=ALERTS_TOPIC)
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--telemetry-limit", type=int, default=20)
    parser.add_argument("--out", default="/tmp/agent-evaluation.json")
    args = parser.parse_args()

    started = time.time_ns()
    try:
        incidents = load_incidents(args.incidents or None)
        if args.incident not in incidents:
            raise RuntimeError(
                f"unknown incident {args.incident!r}; known: {sorted(incidents)}"
            )
        incident = incidents[args.incident]
        payload = consume_latest_monitor_findings(args.topic, timeout=args.timeout)
        findings = payload["findings"]
        telemetry = read_telemetry(args.telemetry_limit)
        evaluation = evaluate_findings(findings, incident["expected_failures"])
        report = {
            "incident": incident,
            "source": {
                "topic": args.topic,
                "agent": payload.get("agent"),
                "published_at": payload.get("ts"),
            },
            "findings": findings,
            "evaluation": evaluation,
            "telemetry": telemetry,
        }
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, default=str)
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        emit_audit("agents", ARCH_ID, "evaluation.run",
                   attributes={"status": "error", "error": type(exc).__name__,
                               "incident": args.incident})
        emit_log("agents", ARCH_ID, f"evaluation failed: {exc}",
                 severity="ERROR", attributes={"incident": args.incident})
        flush(3.0)
        print(f"EVAL-FAILED {type(exc).__name__}: {exc}")
        return 2

    duration_ms = (time.time_ns() - started) / 1_000_000
    emit_audit("agents", ARCH_ID, "evaluation.run",
               attributes={
                   "status": "ok",
                   "incident": args.incident,
                   "score": evaluation["score"],
                   "findings": len(findings),
                   "telemetry_rows": telemetry["sample_rows"],
                   "principal": "svc-agents",
                   "duration_ms": round(duration_ms, 3),
               })
    emit_log("agents", ARCH_ID, "evaluation completed",
             attributes={"incident": args.incident,
                         "score": evaluation["score"],
                         "observed": ",".join(evaluation["raised"])})
    emit_metric("agents", ARCH_ID, "agent.evaluation.score",
                evaluation["score"], attributes={"incident": args.incident})
    emit_trace("agents", ARCH_ID, "evaluation.run", start_ns=started,
               end_ns=time.time_ns(),
               attributes={"incident": args.incident,
                           "score": evaluation["score"]})
    flush(3.0)
    print(
        "EVAL-OK "
        f"incident={args.incident} "
        f"observed={evaluation['raised']} "
        f"expected={evaluation['expected']} "
        f"score={evaluation['score']} "
        f"findings={len(findings)} "
        f"telemetry_rows={telemetry['sample_rows']} "
        f"report={args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
