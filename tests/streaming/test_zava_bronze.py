"""Tests for the platform-owned Zava PostgreSQL -> Bronze ingestion job."""
from __future__ import annotations

import ast
import datetime as dt
import sys
import uuid
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from alembic_platform.streaming.ingest import zava_bronze  # noqa: E402


def test_zava_bronze_discovery_skips_embedding_vector_tables():
    tables = [
        "categories",
        "product_types",
        "products",
        "stores",
        "customers",
        "orders",
        "order_items",
        "inventory",
        "product_description_embeddings",
        "product_image_embeddings",
    ]
    columns = {
        "products": [("product_id", "integer", "int4"), ("product_name", "text", "text")],
        "product_description_embeddings": [
            ("product_id", "integer", "int4"),
            ("description_embedding", "USER-DEFINED", "vector"),
        ],
    }
    selected = zava_bronze.select_source_tables(tables, columns)
    assert selected == [
        "categories",
        "customers",
        "inventory",
        "order_items",
        "orders",
        "product_types",
        "products",
        "stores",
    ]


def test_zava_bronze_prepare_rows_adds_metadata_and_normalizes_values():
    ingested_at = dt.datetime(2026, 12, 20, 16, 30, tzinfo=dt.timezone.utc)
    run_id = "run-1"
    rows = [
        {
            "customer_id": 42,
            "email": "shopper@example.test",
            "primary_store_id": 8,
            "created_at": dt.datetime(2026, 1, 2, 3, 4, 5),
            "total": Decimal("12.50"),
            "rls_user_id": uuid.UUID("00000000-0000-0000-0000-000000000000"),
        }
    ]
    prepared = zava_bronze.prepare_rows(
        rows,
        schema="retail",
        table="customers",
        ingested_at=ingested_at,
        run_id=run_id,
        source_system="postgresql://zava-postgres:5432/zava.retail",
    )
    row = prepared[0]
    assert row["customer_id"] == 42
    assert row["total"] == Decimal("12.50")
    assert row["rls_user_id"] == "00000000-0000-0000-0000-000000000000"
    assert row["_source_table"] == "retail.customers"
    assert row["_source_system"] == "postgresql://zava-postgres:5432/zava.retail"
    assert row["_ingested_at"] == ingested_at
    assert row["_ingestion_run_id"] == "run-1"


def test_zava_bronze_ingest_job_registered_and_compose_wired():
    definitions = (
        ROOT / "src/alembic_platform/compute/orchestration/definitions.py"
    ).read_text()
    tree = ast.parse(definitions)
    names = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert "zava_bronze_ingestion" in names
    assert "zava_bronze_ingestion_op" in names
    assert "zava_bronze_ingestion_schedule" in definitions
    assert "KEYVAULT_BROKER_URL" in definitions
    assert "secret://" in definitions

    compose = (ROOT / "compose/docker-compose.yml").read_text()
    assert "KEYVAULT_BROKER_URL: http://keyvault-broker:8205" in compose
    assert "UC_TOKEN_FILE: /tokens/platform.token" in compose
    assert "../data/uc-tokens:/tokens:ro" in compose
    assert "ZAVA_SOURCE_SECRET_REF" in compose

    dockerfile = (
        ROOT / "src/alembic_platform/streaming/ingest/Dockerfile"
    ).read_text()
    assert "psycopg" in dockerfile
    assert "zava_bronze.py" in dockerfile

    provision = (ROOT / "compose/init/governance/provision-uc-authz.sh").read_text()
    assert "zava_bronze" in provision
