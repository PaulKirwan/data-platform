"""Real TLC ingestion and Bronze-window replay helpers.

Integration checks run in ``compose/verify/compute/verify-workloads.sh``:

Test_REL_TLC_INGEST_01_Behaviour — pinned TLC download, checksum and normalization
Test_REL_INGEST_LAKEHOUSE_03_Behaviour — Bronze window selection for replay
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from alembic_platform.streaming.ingest import seed_loader  # noqa: E402


# Test_REL_TLC_INGEST_01 — real TLC datasets are pinned with HTTPS URLs and SHA-256.
def test_rel_tlc_ingest_01_pinned_dataset_catalog() -> None:
    catalog = seed_loader.load_dataset_catalog()
    entry = catalog[("green", "2024-05")]
    assert entry["url"].startswith("https://")
    assert entry["filename"] == "green_tripdata_2024-05.parquet"
    assert len(entry["sha256"]) == 64
    assert entry["bytes"] > 0
    assert ("yellow", "2024-05") in catalog
    with pytest.raises(RuntimeError):
        seed_loader.dataset_entry("green", "2099-01")


def test_rel_tlc_ingest_01_checksum_verification(tmp_path: Path) -> None:
    path = tmp_path / "dataset.parquet"
    payload = b"pinned-tlc-bytes"
    path.write_bytes(payload)
    assert seed_loader.sha256_file(path) == hashlib.sha256(payload).hexdigest()


def test_rel_tlc_ingest_01_normalizes_real_tlc_shape() -> None:
    start, end = seed_loader.parse_month_window("2024-05")
    row = {
        "vendor_id": 2,
        "pickup_datetime": dt.datetime(2024, 5, 1, 12, 30),
        "dropoff_datetime": dt.datetime(2024, 5, 1, 12, 45),
        "passenger_count": None,
        "trip_distance": 2.4,
        "pickup_location_id": 142,
        "dropoff_location_id": 43,
        "fare_amount": 18.5,
    }
    trip = seed_loader.normalise_tlc_row(row, start, end)
    assert trip is not None
    assert trip["passenger_count"] == 0
    assert trip["trip_key"] == "2-2024-05-01T12:30:00-142"
    assert not list(
        seed_loader.Draft202012Validator(seed_loader.local_schema()).iter_errors(
            seed_loader.event_payload(trip)
        )
    )


def test_rel_tlc_ingest_01_drops_outside_month_and_invalid_rows() -> None:
    start, end = seed_loader.parse_month_window("2024-05")
    base = {
        "vendor_id": 1,
        "pickup_datetime": dt.datetime(2024, 5, 1, 0, 0),
        "dropoff_datetime": dt.datetime(2024, 5, 1, 0, 10),
        "passenger_count": 1,
        "trip_distance": 1.0,
        "pickup_location_id": 10,
        "dropoff_location_id": 20,
        "fare_amount": 10.0,
    }
    assert seed_loader.normalise_tlc_row({**base, "pickup_datetime": dt.datetime(2024, 4, 30, 23, 59)}, start, end) is None
    assert seed_loader.normalise_tlc_row({**base, "vendor_id": 6}, start, end) is None
    assert seed_loader.normalise_tlc_row({**base, "pickup_location_id": 0}, start, end) is None
    assert seed_loader.normalise_tlc_row({**base, "passenger_count": 12}, start, end) is None


# Test_REL_INGEST_LAKEHOUSE_03 — Bronze replay selects a pickup-time window.
def test_rel_ingest_lakehouse_03_bronze_window_filter() -> None:
    from_time = dt.datetime(2024, 5, 1, 0, 0)
    to_time = dt.datetime(2024, 5, 1, 1, 0)
    rows = [
        {
            "vendor_id": 1,
            "pickup_datetime": dt.datetime(2024, 5, 1, 0, 15),
            "dropoff_datetime": dt.datetime(2024, 5, 1, 0, 30),
            "passenger_count": 1,
            "trip_distance": 1.0,
            "pickup_location_id": 10,
            "dropoff_location_id": 20,
            "fare_amount": 10.0,
        },
        {
            "vendor_id": 1,
            "pickup_datetime": dt.datetime(2024, 5, 1, 1, 0),
            "dropoff_datetime": dt.datetime(2024, 5, 1, 1, 10),
            "passenger_count": 1,
            "trip_distance": 1.0,
            "pickup_location_id": 10,
            "dropoff_location_id": 20,
            "fare_amount": 10.0,
        },
    ]
    selected = [
        trip
        for row in rows
        if (trip := seed_loader.normalise_tlc_row(row, from_time, to_time)) is not None
    ]
    assert len(selected) == 1
    assert selected[0]["pickup_datetime"] == dt.datetime(2024, 5, 1, 0, 15)
    assert seed_loader.parse_cli_datetime("2024-05-01T01:00:00Z") == to_time
