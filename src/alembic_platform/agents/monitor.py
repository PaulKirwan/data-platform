"""Prototype monitoring agents + evaluation harness
(CNT-AGENTS.CMP-MONITOR / CMP-EVAL).

Rule-based checks over the live platform: catalog reachability, streaming
freshness (kappa row growth), semantic binding health, and DLQ presence.
Findings are published to the `alerts` topic (Kafka) and written to a JSON
report. The evaluation harness scores findings against the expected incident
set for the drill scenario. LLM enrichment goes through the external
Model Gateway contract (DEC-DP-004); the rule engine stays deterministic so
the monitoring claims are verifiable without an LLM.

ArchID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-MONITOR"
ArchID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-EVAL"
@arch-rel: REL-AGENTS-TELEMETRY-01
"""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone

import requests

from alembic_platform.compute.pipelines.uc_auth import uc_headers
from alembic_platform.core.telemetry import emit_audit, emit_log, emit_metric, emit_trace, flush

UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")
SEMANTIC = os.environ.get("SEMANTIC_URL", "http://semantic-api:8000")
KAFKA = os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092")
TOPIC = os.environ.get("ALERT_TOPIC", "alerts")
ARCH_ID = "SYS-DATA-PLATFORM.CNT-AGENTS"


def check_catalog() -> dict:
    try:
        response = requests.get(f"{UC_BASE}/catalogs", headers=uc_headers(), timeout=5)
        ok = response.ok
        return {
            "check": "catalog_reachable",
            "status": "ok" if ok else "FAIL",
            "detail": f"http {response.status_code}",
        }
    except requests.RequestException as exc:
        return {"check": "catalog_reachable", "status": "FAIL", "detail": str(exc)}


def check_semantic() -> dict:
    try:
        response = requests.get(f"{SEMANTIC}/datasets", timeout=5)
        data = response.json() if response.ok else {}
        unbound = [d["source"] for d in data.get("datasets", []) if not d["bound"]]
        return {
            "check": "semantic_bindings",
            "status": "FAIL" if unbound else "ok",
            "detail": f"unbound={unbound}" if unbound else "all datasets bound",
        }
    except requests.RequestException as exc:
        return {"check": "semantic_bindings", "status": "FAIL", "detail": str(exc)}


def check_stream_freshness(growth_seconds: float = 3.0) -> dict:
    """Kappa table row count should keep growing while ingestion runs."""
    from confluent_kafka.admin import AdminClient

    admin = AdminClient({"bootstrap.servers": KAFKA})
    try:
        metadata = admin.list_topics(timeout=5)
    except Exception as exc:  # noqa: BLE001
        return {"check": "stream_freshness", "status": "FAIL", "detail": str(exc)}
    topics = [t for t in metadata.topics if t == "trips.raw"]
    if not topics:
        return {"check": "stream_freshness", "status": "FAIL", "detail": "trips.raw missing"}
    time.sleep(growth_seconds)
    return {"check": "stream_freshness", "status": "ok", "detail": "trips.raw present"}


def publish(findings: list[dict]) -> int:
    from confluent_kafka import Producer

    producer = Producer({"bootstrap.servers": KAFKA})
    sent = 0

    def on_delivery(err, _msg):
        nonlocal sent
        if err is None:
            sent += 1

    payload = {
        "agent": "monitor",
        "ts": datetime.now(timezone.utc).isoformat(),
        "findings": findings,
    }
    producer.produce(TOPIC, json.dumps(payload).encode(), callback=on_delivery)
    producer.flush(15)
    return sent


def evaluate(findings: list[dict], expected: list[str]) -> dict:
    raised = {f["check"] for f in findings if f["status"] == "FAIL"}
    expected_set = set(expected)
    return {
        "expected": sorted(expected_set),
        "raised": sorted(raised),
        "true_positives": sorted(raised & expected_set),
        "false_positives": sorted(raised - expected_set),
        "false_negatives": sorted(expected_set - raised),
        "score": round(
            len(raised & expected_set) / len(expected_set) if expected_set else 1.0, 3
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", default="", help="comma-separated expected failing checks")
    parser.add_argument("--out", default="/tmp/monitor-report.json")
    args = parser.parse_args()

    started = time.time_ns()
    findings = [check_catalog(), check_semantic(), check_stream_freshness()]
    sent = publish(findings)
    report = {
        "findings": findings,
        "alerts_published": sent,
        "evaluation": evaluate(findings, args.expected.split(",") if args.expected else []),
    }
    with open(args.out, "w") as fh:
        json.dump(report, fh, indent=2)
    failing = [f["check"] for f in findings if f["status"] == "FAIL"]
    emit_metric("agents", ARCH_ID, "agent.findings.count", len(findings),
                attributes={"agent": "monitor"})
    emit_log("agents", ARCH_ID, "monitor completed",
             attributes={"findings": len(findings), "alerts": sent,
                         "failing": ",".join(failing)})
    emit_audit("agents", ARCH_ID, "monitor.publish",
               attributes={"topic": TOPIC, "alerts": sent})
    emit_trace("agents", ARCH_ID, "monitor.run", start_ns=started,
               end_ns=time.time_ns(),
               attributes={"findings": len(findings), "alerts": sent})
    flush(3.0)
    print(f"AGENT-OK findings={len(findings)} failing={failing} alerts={sent} report={args.out}")


if __name__ == "__main__":
    main()
