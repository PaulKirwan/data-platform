"""Tests for the platform Silver and Gold Zava transformation jobs."""
from __future__ import annotations

import ast
import datetime as dt
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from alembic_platform.streaming.ingest import zava_transformations as tx  # noqa: E402

PROCESSED = dt.datetime(2026, 12, 20, 17, 0, tzinfo=dt.timezone.utc)


def test_silver_customers_and_stores_cleanse_without_rls_attribute():
    customers, counts = tx.conform_customers(
        [
            {
                "customer_id": 1,
                "first_name": " Ada ",
                "last_name": " Lovelace ",
                "email": " ADA@EXAMPLE.TEST ",
                "phone": " 555 ",
                "primary_store_id": 8,
                "created_at": dt.datetime(2024, 1, 2, 3, 4, 5),
            },
            {
                "customer_id": 2,
                "first_name": "No",
                "last_name": "Store",
                "email": "not-an-email",
                "phone": None,
                "primary_store_id": 999,
                "created_at": None,
            },
            {
                "customer_id": 1,
                "first_name": "Dup",
                "last_name": "Pk",
                "email": "dup@example.test",
                "phone": None,
                "primary_store_id": 8,
                "created_at": None,
            },
        ],
        {8},
        PROCESSED,
    )
    assert len(customers) == 1
    assert customers[0]["email"] == "ada@example.test"
    assert customers[0]["first_name"] == "Ada"
    assert customers[0]["last_name"] == "Lovelace"
    assert customers[0]["phone"] == "555"
    assert customers[0]["primary_store_id"] == 8
    assert customers[0]["_silver_processed_at"] == PROCESSED
    assert counts["rows_failed"] == 2

    stores, _ = tx.conform_stores(
        [
            {
                "store_id": 1,
                "store_name": " Seattle ",
                "rls_user_id": "00000000-0000-0000-0000-000000000000",
                "is_online": False,
            }
        ],
        PROCESSED,
    )
    assert stores == [
        {
            "store_id": 1,
            "store_name": "Seattle",
            "is_online": False,
            "store_type": "physical",
            "_silver_processed_at": PROCESSED,
        }
    ]
    assert "rls_user_id" not in stores[0]


def test_silver_hierarchy_and_dates():
    categories, _ = tx.conform_categories(
        [{"category_id": 1, "category_name": "Bikes"}], PROCESSED
    )
    types, _ = tx.conform_product_types(
        [{"type_id": 2, "category_id": 1, "type_name": "Road"}],
        {1},
        PROCESSED,
    )
    hierarchy, failed = tx.build_product_categories(types, categories, PROCESSED)
    assert failed == 0
    assert hierarchy == [
        {
            "type_id": 2,
            "type_name": "Road",
            "category_id": 1,
            "category_name": "Bikes",
            "_silver_processed_at": PROCESSED,
        }
    ]

    dates, date_counts = tx.build_dates(
        dt.date(2024, 2, 28), dt.date(2024, 3, 1), PROCESSED
    )
    assert [row["date_id"] for row in dates] == [
        "2024-02-28",
        "2024-02-29",
        "2024-03-01",
    ]
    assert dates[1]["day_of_week"] == "Thursday"
    assert dates[1]["is_weekend"] is False
    assert dates[2]["month_name"] == "March"
    assert date_counts["rows_checked"] == 3


def test_order_items_coalesce_nulls_and_gold_metrics_calculate():
    items, failed = tx.conform_order_items(
        [
            {
                "order_item_id": 10,
                "order_id": 5,
                "store_id": 1,
                "product_id": 2,
                "quantity": 3,
                "unit_price": Decimal("10.00"),
                "discount_percent": None,
                "discount_amount": None,
                "total_amount": Decimal("30.00"),
            },
            {
                "order_item_id": 11,
                "order_id": 5,
                "store_id": 1,
                "product_id": 999,
                "quantity": 1,
                "unit_price": Decimal("5.00"),
                "discount_percent": 0,
                "discount_amount": Decimal("0.00"),
                "total_amount": Decimal("5.00"),
            },
        ],
        {5},
        {1},
        {2},
        PROCESSED,
    )
    assert failed == 1
    assert items[0]["discount_percent"] == 0
    assert items[0]["discount_amount"] == 0.0
    assert items[0]["total_amount"] == 30.0

    orders_by_id = {
        5: {
            "order_id": 5,
            "customer_id": 7,
            "store_id": 1,
            "order_date": dt.date(2024, 5, 10),
        }
    }
    products_by_id = {
        2: {
            "product_id": 2,
            "category_id": 3,
            "type_id": 4,
            "cost": 6.0,
        }
    }
    sales, sales_failed = tx.build_fact_sales(
        items, orders_by_id, products_by_id, PROCESSED
    )
    assert sales_failed == 0
    sale = sales[0]
    assert sale["gross_sales"] == 30.0
    assert sale["net_sales"] == 30.0
    assert sale["gross_profit"] == 12.0
    assert sale["gross_margin"] == 0.4
    assert sale["year"] == 2024
    assert sale["month"] == 5

    orders, _ = tx.build_fact_orders(sales, orders_by_id, PROCESSED)
    assert len(orders) == 1
    assert orders[0]["order_count"] == 1
    assert orders[0]["units_sold"] == 3
    assert orders[0]["net_sales"] == 30.0
    assert orders[0]["average_order_value"] == 30.0

    by_month, _ = tx.build_sales_by_month(
        [
            sale,
            {
                **sale,
                "order_item_id": 20,
                "order_id": 6,
                "order_date": dt.date(2025, 5, 10),
                "year": 2025,
                "net_sales": 45.0,
                "gross_sales": 45.0,
            },
        ],
        PROCESSED,
    )
    assert [(row["year"], row["month"]) for row in by_month] == [
        (2024, 5),
        (2025, 5),
    ]
    assert by_month[0]["yoy_growth"] is None
    assert by_month[1]["yoy_growth"] == 0.5


def test_silver_gold_jobs_and_container_wiring_registered():
    definitions = (
        ROOT / "src/alembic_platform/compute/orchestration/definitions.py"
    ).read_text()
    tree = ast.parse(definitions)
    names = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert {
        "zava_silver_transformation",
        "zava_gold_transformation",
        "zava_silver_transformation_op",
        "zava_gold_transformation_op",
    } <= names
    assert "zava_silver_transformation_schedule" in definitions
    assert "zava_gold_transformation_schedule" in definitions
    dockerfile = (
        ROOT / "src/alembic_platform/streaming/ingest/Dockerfile"
    ).read_text()
    assert "zava_transformations.py" in dockerfile
    provision = (ROOT / "compose/init/governance/provision-uc-authz.sh").read_text()
    assert "zava_silver" in provision
    assert "zava_gold" in provision
