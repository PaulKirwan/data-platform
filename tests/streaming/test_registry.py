"""Trip-event schema contract tests.

These exercise the same JSON Schema that the producer registers in Apicurio
and applies before producing to Kafka.
"""
from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA = json.loads(
    (Path(__file__).parents[2] / "src/alembic_platform/streaming/ingest/trip_event.schema.json").read_text()
)
VALIDATOR = Draft202012Validator(SCHEMA)

VALID = {
    "vendor_id": 1,
    "pickup_datetime": "2024-05-01T08:00:00",
    "dropoff_datetime": "2024-05-01T08:20:00",
    "passenger_count": 2,
    "trip_distance": 3.4,
    "pickup_location_id": 142,
    "dropoff_location_id": 43,
    "fare_amount": 18.5,
    "trip_key": "1-2024-05-01T08:00:00-142",
}

# Test_REL_INGEST_REGISTRY_01 — producer validates each payload before produce.
# Test_REL_INGEST_REGISTRY_02 — the checked-in contract is the registry schema.
def test_trip_event_schema_accepts_a_valid_event():
    assert not list(VALIDATOR.iter_errors(VALID))


def test_trip_event_schema_rejects_unknown_fields():
    payload = {**VALID, "unexpected": "value"}
    assert list(VALIDATOR.iter_errors(payload))


def test_trip_event_schema_rejects_an_unknown_vendor():
    payload = {**VALID, "vendor_id": 99}
    assert list(VALIDATOR.iter_errors(payload))
