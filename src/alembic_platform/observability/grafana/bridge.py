"""Alert webhook bridge (CNT-GRAFANA.CMP-ALERTBRIDGE).

Receives Grafana alert webhooks and publishes them onto the Kafka `alerts`
topic (REL-GRAFANA-KAFKA-01).

ArchID = "SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-ALERTBRIDGE"
@arch-rel: REL-GRAFANA-TELEMETRY-01
"""
from __future__ import annotations

import json
import os

from confluent_kafka import Producer
from fastapi import FastAPI, Request

from alembic_platform.core.telemetry import install_fastapi

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092")
TOPIC = os.environ.get("ALERT_TOPIC", "alerts")

app = FastAPI(title="Grafana Alert Bridge")
install_fastapi(app, "grafana-alert-bridge", "SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-ALERTBRIDGE")
producer = Producer({"bootstrap.servers": BOOTSTRAP})


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/grafana/alerts")
async def grafana_webhook(request: Request) -> dict:
    payload = await request.json()
    producer.produce(
        TOPIC,
        json.dumps({"source": "grafana", "payload": payload}).encode(),
    )
    producer.flush(10)
    return {"published": True, "topic": TOPIC}
