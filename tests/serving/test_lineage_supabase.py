"""Unit tests for the Supabase catalog mirror helper and lineage config."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from alembic_platform.serving.supabase import sync_catalog  # noqa: E402


def test_build_rows_flattens_catalog_inventory_and_sorts() -> None:
    catalogs = [{"name": "platform"}]
    schemas = {"platform": [{"name": "kappa"}, {"name": "bronze"}]}
    tables = {
        ("platform", "kappa"): [
            {"name": "trips", "table_type": "MANAGED", "data_source_format": "ICEBERG"},
        ],
        ("platform", "bronze"): [
            {"name": "trips", "storage_location": "s3://lakehouse/platform/bronze/trips"},
        ],
    }
    rows = sync_catalog.build_rows(catalogs, schemas, tables, synced_at="2026-12-18T00:00:00Z")
    assert [row["full_name"] for row in rows] == [
        "platform.bronze.trips",
        "platform.kappa.trips",
    ]
    assert rows[0]["schema_name"] == "bronze"
    assert rows[1]["data_source_format"] == "ICEBERG"
    assert all(row["synced_at"] == "2026-12-18T00:00:00Z" for row in rows)


def test_build_rows_skips_unnamed_entries() -> None:
    rows = sync_catalog.build_rows(
        [{"name": ""}, {"name": "platform"}],
        {"platform": [{"name": ""}, {"name": "bronze"}]},
        {("platform", "bronze"): [{"name": ""}, {"name": "trips"}]},
    )
    assert [row["full_name"] for row in rows] == ["platform.bronze.trips"]


def test_upsert_rows_accepts_empty_inventory_without_network(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise AssertionError("network should not be called for an empty inventory")

    monkeypatch.setattr(sync_catalog.requests, "post", fail)
    assert sync_catalog.upsert_rows([], service_role_key="key") == []
