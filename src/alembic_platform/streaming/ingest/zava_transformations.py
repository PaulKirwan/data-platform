"""Zava Bronze -> Silver -> Gold platform transformation jobs.

Published as platform-owned Dagster jobs ``zava_silver_transformation`` and
``zava_gold_transformation`` and invoked by the control-plane transformation
trigger. Reads/writes Iceberg through Unity Catalog REST + lakehouse S3 with a
fresh UC token. Records data-quality results alongside the conformed tables.

ArchID = "SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER"
@arch-rel: REL-INGEST-LAKEHOUSE-03
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import json
import math
import os
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Mapping

ARCH_ID = "SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER"


def _emit_log(message: str, *, attrs: Mapping[str, Any] | None = None) -> None:
    try:
        try:
            from telemetry import emit_log  # type: ignore
        except ImportError:
            from alembic_platform.core.telemetry import emit_log  # type: ignore

        emit_log("ingest", ARCH_ID, message, attributes=dict(attrs or {}))
    except Exception:  # noqa: BLE001 - telemetry is fail-open
        pass


def _num(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result if math.isfinite(result) else default


def _int(value: Any, default: int = 0) -> int:
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _counts(checked: int) -> dict[str, int]:
    return {"rows_checked": checked, "rows_failed": 0}


def _fail(counts: dict[str, int], reason: str) -> None:
    counts["rows_failed"] = counts.get("rows_failed", 0) + 1
    counts[reason] = counts.get(reason, 0) + 1


def conform_stores(
    rows: Iterable[Mapping[str, Any]], processed_at: dt.datetime
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    source = list(rows)
    counts = _counts(len(source))
    seen: set[int] = set()
    clean: list[dict[str, Any]] = []
    for row in source:
        store_id = row.get("store_id")
        name = _text(row.get("store_name"))
        if store_id is None or name == "":
            _fail(counts, "missing_required")
            continue
        store_id_int = _int(store_id, -1)
        if store_id_int in seen:
            _fail(counts, "duplicate_key")
            continue
        seen.add(store_id_int)
        online = bool(row.get("is_online"))
        clean.append(
            {
                "store_id": store_id_int,
                "store_name": name,
                "is_online": online,
                "store_type": "online" if online else "physical",
                "_silver_processed_at": processed_at,
            }
        )
    return clean, counts


def conform_customers(
    rows: Iterable[Mapping[str, Any]],
    store_ids: set[int],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    source = list(rows)
    counts = _counts(len(source))
    seen: set[int] = set()
    clean: list[dict[str, Any]] = []
    for row in source:
        customer_id = row.get("customer_id")
        if customer_id is None:
            _fail(counts, "missing_required")
            continue
        customer_id_int = _int(customer_id, -1)
        if customer_id_int in seen:
            _fail(counts, "duplicate_key")
            continue
        seen.add(customer_id_int)
        email = _text(row.get("email")).lower()
        if "@" not in email or email.startswith("@") or email.endswith("@"):
            _fail(counts, "invalid_email")
            continue
        primary_store = row.get("primary_store_id")
        if primary_store is not None:
            primary_store = _int(primary_store, -1)
            if primary_store not in store_ids:
                _fail(counts, "invalid_primary_store")
                continue
        else:
            primary_store = None
        first_name = _text(row.get("first_name"))
        last_name = _text(row.get("last_name"))
        if first_name == "" or last_name == "":
            _fail(counts, "missing_required")
            continue
        phone = _text(row.get("phone")) or None
        clean.append(
            {
                "customer_id": customer_id_int,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "phone": phone,
                "primary_store_id": primary_store,
                "created_at": row.get("created_at"),
                "_silver_processed_at": processed_at,
            }
        )
    return clean, counts


def conform_categories(
    rows: Iterable[Mapping[str, Any]], processed_at: dt.datetime
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    source = list(rows)
    counts = _counts(len(source))
    seen: set[int] = set()
    clean: list[dict[str, Any]] = []
    for row in source:
        category_id = row.get("category_id")
        name = _text(row.get("category_name"))
        if category_id is None or name == "":
            _fail(counts, "missing_required")
            continue
        category_id_int = _int(category_id, -1)
        if category_id_int in seen:
            _fail(counts, "duplicate_key")
            continue
        seen.add(category_id_int)
        clean.append(
            {
                "category_id": category_id_int,
                "category_name": name,
                "_silver_processed_at": processed_at,
            }
        )
    return clean, counts


def conform_product_types(
    rows: Iterable[Mapping[str, Any]],
    category_ids: set[int],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    source = list(rows)
    counts = _counts(len(source))
    seen: set[int] = set()
    clean: list[dict[str, Any]] = []
    for row in source:
        type_id = row.get("type_id")
        category_id = row.get("category_id")
        name = _text(row.get("type_name"))
        if type_id is None or category_id is None or name == "":
            _fail(counts, "missing_required")
            continue
        type_id_int = _int(type_id, -1)
        category_id_int = _int(category_id, -1)
        if type_id_int in seen:
            _fail(counts, "duplicate_key")
            continue
        if category_id_int not in category_ids:
            _fail(counts, "orphan_category")
            continue
        seen.add(type_id_int)
        clean.append(
            {
                "type_id": type_id_int,
                "type_name": name,
                "category_id": category_id_int,
                "_silver_processed_at": processed_at,
            }
        )
    return clean, counts


def build_product_categories(
    product_types: Iterable[Mapping[str, Any]],
    categories: Iterable[Mapping[str, Any]],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    category_names = {
        _int(item.get("category_id"), -1): _text(item.get("category_name"))
        for item in categories
    }
    types_list = list(product_types)
    failed = 0
    clean: list[dict[str, Any]] = []
    for item in types_list:
        category_id = _int(item.get("category_id"), -1)
        category_name = category_names.get(category_id)
        if not category_name:
            failed += 1
            continue
        clean.append(
            {
                "type_id": _int(item.get("type_id"), -1),
                "type_name": _text(item.get("type_name")),
                "category_id": category_id,
                "category_name": category_name,
                "_silver_processed_at": processed_at,
            }
        )
    return clean, failed


def conform_products(
    rows: Iterable[Mapping[str, Any]],
    category_ids: set[int],
    type_ids: set[int],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    source = list(rows)
    counts = _counts(len(source))
    seen: set[int] = set()
    clean: list[dict[str, Any]] = []
    for row in source:
        product_id = row.get("product_id")
        name = _text(row.get("product_name"))
        sku = _text(row.get("sku"))
        if product_id is None or name == "" or sku == "":
            _fail(counts, "missing_required")
            continue
        product_id_int = _int(product_id, -1)
        if product_id_int in seen:
            _fail(counts, "duplicate_key")
            continue
        category_id = _int(row.get("category_id"), -1)
        type_id = _int(row.get("type_id"), -1)
        if category_id not in category_ids or type_id not in type_ids:
            _fail(counts, "orphan_reference")
            continue
        seen.add(product_id_int)
        cost = _num(row.get("cost"), -1.0)
        base_price = _num(row.get("base_price"), -1.0)
        if cost < 0 or base_price < 0:
            _fail(counts, "negative_price")
            continue
        clean.append(
            {
                "product_id": product_id_int,
                "sku": sku,
                "product_name": name,
                "category_id": category_id,
                "type_id": type_id,
                "cost": cost,
                "base_price": base_price,
                "gross_margin_percent": _num(
                    row.get("gross_margin_percent"), 33.0
                ),
                "product_description": _text(row.get("product_description")) or None,
                "_silver_processed_at": processed_at,
            }
        )
    return clean, counts


def conform_orders(
    rows: Iterable[Mapping[str, Any]],
    customer_ids: set[int],
    store_ids: set[int],
    processed_at: dt.datetime,
    *,
    today: dt.date | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    source = list(rows)
    counts = _counts(len(source))
    seen: set[int] = set()
    today = today or processed_at.date()
    future = 0
    clean: list[dict[str, Any]] = []
    for row in source:
        order_id = row.get("order_id")
        order_date = row.get("order_date")
        if order_id is None or order_date is None:
            _fail(counts, "missing_required")
            continue
        order_id_int = _int(order_id, -1)
        if order_id_int in seen:
            _fail(counts, "duplicate_key")
            continue
        customer_id = _int(row.get("customer_id"), -1)
        store_id = _int(row.get("store_id"), -1)
        if customer_id not in customer_ids:
            _fail(counts, "orphan_customer")
            continue
        if store_id not in store_ids:
            _fail(counts, "orphan_store")
            continue
        if isinstance(order_date, dt.datetime):
            order_date = order_date.date()
        if not isinstance(order_date, dt.date):
            _fail(counts, "invalid_order_date")
            continue
        seen.add(order_id_int)
        is_future = order_date > today
        if is_future:
            future += 1
        clean.append(
            {
                "order_id": order_id_int,
                "customer_id": customer_id,
                "store_id": store_id,
                "order_date": order_date,
                "is_future_order": is_future,
                "_silver_processed_at": processed_at,
            }
        )
    counts["future_orders"] = future
    return clean, counts


def conform_order_items(
    rows: Iterable[Mapping[str, Any]],
    order_ids: set[int],
    store_ids: set[int],
    product_ids: set[int],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    source = list(rows)
    seen: set[int] = set()
    failed = 0
    clean: list[dict[str, Any]] = []
    for row in source:
        order_item_id = row.get("order_item_id")
        order_id = _int(row.get("order_id"), -1)
        store_id = _int(row.get("store_id"), -1)
        product_id = _int(row.get("product_id"), -1)
        quantity = _int(row.get("quantity"), 0)
        if (
            order_item_id is None
            or order_item_id in seen
            or order_id not in order_ids
            or store_id not in store_ids
            or product_id not in product_ids
            or quantity <= 0
        ):
            failed += 1
            continue
        unit_price = _num(row.get("unit_price"), -1.0)
        total_amount = _num(row.get("total_amount"), -1.0)
        if unit_price < 0 or total_amount < 0:
            failed += 1
            continue
        order_item_id_int = _int(order_item_id, -1)
        seen.add(order_item_id)
        discount_percent = _int(row.get("discount_percent"), 0)
        discount_amount = _num(row.get("discount_amount"), 0.0)
        clean.append(
            {
                "order_item_id": order_item_id_int,
                "order_id": order_id,
                "store_id": store_id,
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "discount_percent": discount_percent,
                "discount_amount": discount_amount,
                "total_amount": total_amount,
                "_silver_processed_at": processed_at,
            }
        )
    return clean, failed


def conform_inventory(
    rows: Iterable[Mapping[str, Any]],
    store_ids: set[int],
    product_ids: set[int],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    source = list(rows)
    seen: set[tuple[int, int]] = set()
    failed = 0
    clean: list[dict[str, Any]] = []
    for row in source:
        store_id = _int(row.get("store_id"), -1)
        product_id = _int(row.get("product_id"), -1)
        stock_level = _int(row.get("stock_level"), -1)
        key = (store_id, product_id)
        if (
            store_id not in store_ids
            or product_id not in product_ids
            or stock_level < 0
            or key in seen
        ):
            failed += 1
            continue
        seen.add(key)
        clean.append(
            {
                "store_id": store_id,
                "product_id": product_id,
                "stock_level": stock_level,
                "_silver_processed_at": processed_at,
            }
        )
    return clean, failed


def build_dates(
    start_date: dt.date | None,
    end_date: dt.date | None,
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    if start_date is None or end_date is None or end_date < start_date:
        return [], {"rows_checked": 0, "rows_failed": 0}
    rows: list[dict[str, Any]] = []
    cursor = start_date
    while cursor <= end_date:
        iso = cursor.isocalendar()
        rows.append(
            {
                "date_id": cursor.isoformat(),
                "date": cursor,
                "year": cursor.year,
                "quarter": (cursor.month - 1) // 3 + 1,
                "month": cursor.month,
                "month_name": calendar.month_name[cursor.month],
                "day": cursor.day,
                "day_of_week": cursor.strftime("%A"),
                "week": iso.week,
                "is_weekend": cursor.weekday() >= 5,
                "_silver_processed_at": processed_at,
            }
        )
        cursor += dt.timedelta(days=1)
    return rows, {"rows_checked": len(rows), "rows_failed": 0}


def build_fact_sales(
    order_items: Iterable[Mapping[str, Any]],
    orders_by_id: Mapping[int, Mapping[str, Any]],
    products_by_id: Mapping[int, Mapping[str, Any]],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    failed = 0
    rows: list[dict[str, Any]] = []
    for item in order_items:
        order_id = _int(item.get("order_id"), -1)
        product_id = _int(item.get("product_id"), -1)
        order = orders_by_id.get(order_id)
        product = products_by_id.get(product_id)
        if order is None or product is None:
            failed += 1
            continue
        order_date = order.get("order_date")
        if isinstance(order_date, dt.datetime):
            order_date = order_date.date()
        quantity = _int(item.get("quantity"), 0)
        unit_price = _num(item.get("unit_price"), 0.0)
        net_sales = round(_num(item.get("total_amount"), 0.0), 2)
        gross_sales = round(quantity * unit_price, 2)
        cost = _num(product.get("cost"), 0.0)
        gross_profit = round(net_sales - quantity * cost, 2)
        gross_margin = (
            round(gross_profit / net_sales, 6) if net_sales else 0.0
        )
        rows.append(
            {
                "order_item_id": _int(item.get("order_item_id"), -1),
                "order_id": order_id,
                "order_date": order_date,
                "year": order_date.year if isinstance(order_date, dt.date) else 0,
                "month": order_date.month if isinstance(order_date, dt.date) else 0,
                "customer_id": _int(order.get("customer_id"), -1),
                "store_id": _int(item.get("store_id"), -1),
                "product_id": product_id,
                "category_id": _int(product.get("category_id"), -1),
                "type_id": _int(product.get("type_id"), -1),
                "quantity": quantity,
                "unit_price": unit_price,
                "discount_percent": _int(item.get("discount_percent"), 0),
                "discount_amount": _num(item.get("discount_amount"), 0.0),
                "gross_sales": gross_sales,
                "net_sales": net_sales,
                "gross_profit": gross_profit,
                "gross_margin": gross_margin,
                "_gold_processed_at": processed_at,
            }
        )
    return rows, failed


def build_fact_orders(
    fact_sales: Iterable[Mapping[str, Any]],
    orders_by_id: Mapping[int, Mapping[str, Any]],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    grouped: dict[int, list[Mapping[str, Any]]] = {}
    for sale in fact_sales:
        grouped.setdefault(_int(sale.get("order_id"), -1), []).append(sale)
    rows: list[dict[str, Any]] = []
    failed = 0
    for order_id in sorted(grouped):
        order = orders_by_id.get(order_id)
        if order is None:
            failed += 1
            continue
        items = grouped[order_id]
        order_date = order.get("order_date")
        if isinstance(order_date, dt.datetime):
            order_date = order_date.date()
        net_sales = round(sum(_num(item.get("net_sales"), 0.0) for item in items), 2)
        gross_sales = round(sum(_num(item.get("gross_sales"), 0.0) for item in items), 2)
        gross_profit = round(
            sum(_num(item.get("gross_profit"), 0.0) for item in items), 2
        )
        gross_margin = round(gross_profit / net_sales, 6) if net_sales else 0.0
        rows.append(
            {
                "order_id": order_id,
                "customer_id": _int(order.get("customer_id"), -1),
                "store_id": _int(order.get("store_id"), -1),
                "order_date": order_date,
                "year": order_date.year if isinstance(order_date, dt.date) else 0,
                "month": order_date.month if isinstance(order_date, dt.date) else 0,
                "order_count": 1,
                "item_count": len(items),
                "units_sold": sum(_int(item.get("quantity"), 0) for item in items),
                "gross_sales": gross_sales,
                "net_sales": net_sales,
                "gross_profit": gross_profit,
                "gross_margin": gross_margin,
                "average_order_value": net_sales,
                "_gold_processed_at": processed_at,
            }
        )
    return rows, failed


def build_fact_inventory(
    inventory: Iterable[Mapping[str, Any]],
    products_by_id: Mapping[int, Mapping[str, Any]],
    stores_by_id: Mapping[int, Mapping[str, Any]],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    failed = 0
    rows: list[dict[str, Any]] = []
    snapshot_date = processed_at.date()
    for item in inventory:
        store_id = _int(item.get("store_id"), -1)
        product_id = _int(item.get("product_id"), -1)
        store = stores_by_id.get(store_id)
        product = products_by_id.get(product_id)
        if store is None or product is None:
            failed += 1
            continue
        quantity = _int(item.get("stock_level"), 0)
        unit_cost = _num(product.get("cost"), 0.0)
        rows.append(
            {
                "store_id": store_id,
                "product_id": product_id,
                "category_id": _int(product.get("category_id"), -1),
                "type_id": _int(product.get("type_id"), -1),
                "snapshot_date": snapshot_date,
                "inventory_quantity": quantity,
                "unit_cost": unit_cost,
                "inventory_value": round(quantity * unit_cost, 2),
                "_gold_processed_at": processed_at,
            }
        )
    return rows, failed


def _aggregate_sales(
    sales: Iterable[Mapping[str, Any]], key_fields: tuple[str, ...], processed_at: dt.datetime
) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], list[Mapping[str, Any]]] = {}
    for row in sales:
        key = tuple(row.get(field) for field in key_fields)
        groups.setdefault(key, []).append(row)
    result: list[dict[str, Any]] = []
    def sort_key(item: tuple[Any, ...]) -> tuple[tuple[int, Any], ...]:
        return tuple(
            (0, float(part)) if isinstance(part, (int, float)) and not isinstance(part, bool) else (1, str(part))
            for part in item
        )

    for key in sorted(groups, key=sort_key):
        items = groups[key]
        net = round(sum(_num(item.get("net_sales"), 0.0) for item in items), 2)
        gross = round(sum(_num(item.get("gross_sales"), 0.0) for item in items), 2)
        profit = round(sum(_num(item.get("gross_profit"), 0.0) for item in items), 2)
        orders = {_int(item.get("order_id"), -1) for item in items}
        base = {field: key[index] for index, field in enumerate(key_fields)}
        base.update(
            {
                "order_count": len(orders),
                "units_sold": sum(_int(item.get("quantity"), 0) for item in items),
                "gross_sales": gross,
                "net_sales": net,
                "gross_profit": profit,
                "gross_margin": round(profit / net, 6) if net else 0.0,
                "average_order_value": round(net / len(orders), 2) if orders else 0.0,
                "_gold_processed_at": processed_at,
            }
        )
        result.append(base)
    return result


def build_sales_by_product(
    sales: Iterable[Mapping[str, Any]],
    products_by_id: Mapping[int, Mapping[str, Any]],
    categories_by_id: Mapping[int, Mapping[str, Any]],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    aggregated = _aggregate_sales(sales, ("product_id", "category_id"), processed_at)
    rows: list[dict[str, Any]] = []
    failed = 0
    for row in aggregated:
        product = products_by_id.get(_int(row["product_id"], -1))
        if product is None:
            failed += 1
            continue
        category = categories_by_id.get(_int(row["category_id"], -1), {})
        row = dict(row)
        row["product_name"] = _text(product.get("product_name"))
        row["category_name"] = _text(category.get("category_name")) or None
        rows.append(row)
    return rows, failed


def build_sales_by_category(
    sales: Iterable[Mapping[str, Any]],
    categories_by_id: Mapping[int, Mapping[str, Any]],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    aggregated = _aggregate_sales(sales, ("category_id",), processed_at)
    rows: list[dict[str, Any]] = []
    failed = 0
    for row in aggregated:
        category = categories_by_id.get(_int(row["category_id"], -1))
        if category is None:
            failed += 1
            continue
        row = dict(row)
        row["category_name"] = _text(category.get("category_name"))
        rows.append(row)
    return rows, failed


def build_sales_by_store(
    sales: Iterable[Mapping[str, Any]],
    stores_by_id: Mapping[int, Mapping[str, Any]],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    aggregated = _aggregate_sales(sales, ("store_id",), processed_at)
    rows: list[dict[str, Any]] = []
    failed = 0
    for row in aggregated:
        store = stores_by_id.get(_int(row["store_id"], -1))
        if store is None:
            failed += 1
            continue
        row = dict(row)
        row["store_name"] = _text(store.get("store_name"))
        row["is_online"] = bool(store.get("is_online"))
        rows.append(row)
    return rows, failed


def build_sales_by_month(
    sales: Iterable[Mapping[str, Any]],
    processed_at: dt.datetime,
) -> tuple[list[dict[str, Any]], int]:
    aggregated = _aggregate_sales(sales, ("year", "month"), processed_at)
    by_key = {(_int(row["year"], 0), _int(row["month"], 0)): row for row in aggregated}
    rows: list[dict[str, Any]] = []
    for row in aggregated:
        row = dict(row)
        year = _int(row.get("year"), 0)
        month = _int(row.get("month"), 0)
        previous = by_key.get((year - 1, month))
        if previous is None or _num(previous.get("net_sales"), 0.0) == 0:
            row["yoy_growth"] = None
        else:
            previous_net = _num(previous.get("net_sales"), 0.0)
            row["yoy_growth"] = round(
                (_num(row.get("net_sales"), 0.0) - previous_net) / previous_net, 6
            )
        rows.append(row)
    return rows, 0


def build_metrics_overview(
    fact_orders: Iterable[Mapping[str, Any]],
    fact_inventory: Iterable[Mapping[str, Any]],
    processed_at: dt.datetime,
) -> list[dict[str, Any]]:
    orders = list(fact_orders)
    inventory = list(fact_inventory)
    gross_sales = round(sum(_num(row.get("gross_sales"), 0.0) for row in orders), 2)
    net_sales = round(sum(_num(row.get("net_sales"), 0.0) for row in orders), 2)
    gross_profit = round(sum(_num(row.get("gross_profit"), 0.0) for row in orders), 2)
    order_count = len(orders)
    units_sold = sum(_int(row.get("units_sold"), 0) for row in orders)
    inventory_quantity = sum(
        _int(row.get("inventory_quantity"), 0) for row in inventory
    )
    inventory_value = round(
        sum(_num(row.get("inventory_value"), 0.0) for row in inventory), 2
    )
    values = {
        "gross_sales": gross_sales,
        "net_sales": net_sales,
        "units_sold": float(units_sold),
        "order_count": float(order_count),
        "average_order_value": round(net_sales / order_count, 2)
        if order_count
        else 0.0,
        "gross_profit": gross_profit,
        "gross_margin": round(gross_profit / net_sales, 6) if net_sales else 0.0,
        "inventory_quantity": float(inventory_quantity),
        "inventory_value": inventory_value,
    }
    return [
        {"metric": name, "value": float(values[name]), "_gold_processed_at": processed_at}
        for name in sorted(values)
    ]


def _duc_token() -> str:
    static = os.environ.get("UC_TOKEN")
    if static:
        return static
    path = Path(os.environ.get("UC_TOKEN_FILE", "/tokens/platform.token"))
    try:
        token = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise RuntimeError(
            f"cannot read UC token file {path}; mount data/uc-tokens"
        ) from exc
    if not token:
        raise RuntimeError(f"UC token file {path} is empty")
    return token


def _catalog():
    from pyiceberg.catalog import load_catalog

    catalog_name = os.environ.get("ZAVA_PLATFORM_CATALOG", "platform")
    return load_catalog(
        catalog_name,
        **{
            "type": "rest",
            "uri": os.environ.get(
                "ICEBERG_URI",
                "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
            ),
            "warehouse": catalog_name,
            "token": _duc_token(),
            "s3.endpoint": os.environ.get("S3_ENDPOINT", "http://lakehouse:9000"),
            "s3.path-style-access": "true",
            "s3.access-key-id": os.environ.get("LAKEHOUSE_ROOT_USER", ""),
            "s3.secret-access-key": os.environ.get("LAKEHOUSE_ROOT_PASSWORD", ""),
            "s3.region": os.environ.get("AWS_REGION", "us-east-1"),
        },
    )


def read_rows(catalog: Any, namespace: str, table: str) -> list[dict[str, Any]]:
    table_obj = catalog.load_table(f"{namespace}.{table}")
    return table_obj.scan().to_arrow().to_pylist()


def write_rows(
    catalog: Any, namespace: str, table: str, rows: list[dict[str, Any]]
) -> int:
    import pyarrow as pa

    arrow = pa.Table.from_pylist(rows) if rows else pa.table({})
    full_name = f"{namespace}.{table}"
    try:
        table_obj = catalog.load_table(full_name)
    except Exception:  # noqa: BLE001 - create on first run
        catalog.create_namespace_if_not_exists(namespace)
        table_obj = catalog.create_table(full_name, schema=arrow.schema)
    table_obj.overwrite(arrow)
    return len(rows)


def _dq_row(
    run_id: str,
    layer: str,
    table: str,
    check_id: str,
    description: str,
    severity: str,
    rows_checked: int,
    rows_failed: int,
    processed_at: dt.datetime,
) -> dict[str, Any]:
    status = "pass" if rows_failed == 0 else ("warn" if severity == "warn" else "fail")
    return {
        "run_id": run_id,
        "layer": layer,
        "table_name": table,
        "check_id": check_id,
        "description": description,
        "severity": severity,
        "rows_checked": rows_checked,
        "rows_failed": rows_failed,
        "status": status,
        "checked_at": processed_at,
    }


def _table_dq(
    run_id: str,
    layer: str,
    table: str,
    counts: Mapping[str, int],
    processed_at: dt.datetime,
) -> list[dict[str, Any]]:
    rows = [
        _dq_row(
            run_id,
            layer,
            table,
            "valid_records",
            "Rows conform to required identifiers, types and references",
            "error",
            _int(counts.get("rows_checked"), 0),
            _int(counts.get("rows_failed"), 0),
            processed_at,
        )
    ]
    for key, value in sorted(counts.items()):
        if key in ("rows_checked", "rows_failed", "future_orders") or not value:
            continue
        rows.append(
            _dq_row(
                run_id,
                layer,
                table,
                key,
                f"Failed check: {key}",
                "error",
                _int(counts.get("rows_checked"), 0),
                _int(value, 0),
                processed_at,
            )
        )
    if "future_orders" in counts:
        rows.append(
            _dq_row(
                run_id,
                layer,
                table,
                "future_order_dates",
                "Future-dated orders are flagged rather than dropped",
                "warn",
                _int(counts.get("rows_checked"), 0),
                _int(counts.get("future_orders"), 0),
                processed_at,
            )
        )
    return rows


def _write_layer(
    catalog: Any,
    namespace: str,
    tables: Mapping[str, list[dict[str, Any]]],
) -> int:
    total = 0
    for name in sorted(tables):
        count = write_rows(catalog, namespace, name, tables[name])
        total += count
        print(f"ZAVA-LAYER-TABLE layer={namespace} table={name} rows={count}", flush=True)
    return total


def run_silver(catalog: Any, run_id: str) -> tuple[int, int]:
    processed_at = dt.datetime.now(dt.timezone.utc)
    bronze = {
        name: read_rows(catalog, "zava_bronze", name)
        for name in (
            "categories",
            "customers",
            "inventory",
            "order_items",
            "orders",
            "product_types",
            "products",
            "stores",
        )
    }
    stores, store_counts = conform_stores(bronze["stores"], processed_at)
    store_ids = {row["store_id"] for row in stores}
    customers, customer_counts = conform_customers(
        bronze["customers"], store_ids, processed_at
    )
    categories, category_counts = conform_categories(
        bronze["categories"], processed_at
    )
    category_ids = {row["category_id"] for row in categories}
    product_types, type_counts = conform_product_types(
        bronze["product_types"], category_ids, processed_at
    )
    type_ids = {row["type_id"] for row in product_types}
    hierarchy, hierarchy_failed = build_product_categories(
        product_types, categories, processed_at
    )
    products, product_counts = conform_products(
        bronze["products"], category_ids, type_ids, processed_at
    )
    product_ids = {row["product_id"] for row in products}
    customer_ids = {row["customer_id"] for row in customers}
    orders, order_counts = conform_orders(
        bronze["orders"], customer_ids, store_ids, processed_at
    )
    order_ids = {row["order_id"] for row in orders}
    order_items, item_failed = conform_order_items(
        bronze["order_items"], order_ids, store_ids, product_ids, processed_at
    )
    inventory, inventory_failed = conform_inventory(
        bronze["inventory"], store_ids, product_ids, processed_at
    )
    start_date = min((row["order_date"] for row in orders), default=None)
    end_date = max((row["order_date"] for row in orders), default=None)
    dates, date_counts = build_dates(start_date, end_date, processed_at)

    silver_tables = {
        "stores": stores,
        "customers": customers,
        "categories": categories,
        "product_types": product_types,
        "products": products,
        "product_categories": hierarchy,
        "orders": orders,
        "order_items": order_items,
        "inventory": inventory,
        "dates": dates,
    }
    dq: list[dict[str, Any]] = []
    dq.extend(_table_dq(run_id, "silver", "stores", store_counts, processed_at))
    dq.extend(_table_dq(run_id, "silver", "customers", customer_counts, processed_at))
    dq.extend(_table_dq(run_id, "silver", "categories", category_counts, processed_at))
    dq.extend(_table_dq(run_id, "silver", "product_types", type_counts, processed_at))
    dq.extend(
        _table_dq(
            run_id,
            "silver",
            "product_categories",
            {"rows_checked": len(product_types), "rows_failed": hierarchy_failed},
            processed_at,
        )
    )
    dq.extend(_table_dq(run_id, "silver", "products", product_counts, processed_at))
    dq.extend(_table_dq(run_id, "silver", "orders", order_counts, processed_at))
    dq.extend(
        _table_dq(
            run_id,
            "silver",
            "order_items",
            {"rows_checked": len(bronze["order_items"]), "rows_failed": item_failed},
            processed_at,
        )
    )
    dq.extend(
        _table_dq(
            run_id,
            "silver",
            "inventory",
            {"rows_checked": len(bronze["inventory"]), "rows_failed": inventory_failed},
            processed_at,
        )
    )
    dq.extend(_table_dq(run_id, "silver", "dates", date_counts, processed_at))
    silver_tables["dq_results"] = dq
    total = _write_layer(catalog, "zava_silver", silver_tables)
    return total, len(dq)


def run_gold(catalog: Any, run_id: str) -> tuple[int, int]:
    processed_at = dt.datetime.now(dt.timezone.utc)
    silver = {
        name: read_rows(catalog, "zava_silver", name)
        for name in (
            "categories",
            "customers",
            "inventory",
            "order_items",
            "orders",
            "product_categories",
            "products",
            "stores",
            "dates",
        )
    }
    customers_by_id = {row["customer_id"]: row for row in silver["customers"]}
    products_by_id = {row["product_id"]: row for row in silver["products"]}
    orders_by_id = {row["order_id"]: row for row in silver["orders"]}
    stores_by_id = {row["store_id"]: row for row in silver["stores"]}
    categories_by_id = {row["category_id"]: row for row in silver["categories"]}
    dim_customer = [
        {
            "customer_id": row["customer_id"],
            "first_name": row.get("first_name"),
            "last_name": row.get("last_name"),
            "email": row.get("email"),
            "primary_store_id": row.get("primary_store_id"),
            "customer_since": row.get("created_at"),
            "_gold_processed_at": processed_at,
        }
        for row in sorted(silver["customers"], key=lambda item: item["customer_id"])
    ]
    dim_product = [
        {
            "product_id": row["product_id"],
            "sku": row.get("sku"),
            "product_name": row.get("product_name"),
            "category_id": row.get("category_id"),
            "type_id": row.get("type_id"),
            "cost": row.get("cost"),
            "base_price": row.get("base_price"),
            "gross_margin_percent": row.get("gross_margin_percent"),
            "product_description": row.get("product_description"),
            "_gold_processed_at": processed_at,
        }
        for row in sorted(silver["products"], key=lambda item: item["product_id"])
    ]
    dim_store = [
        {
            "store_id": row["store_id"],
            "store_name": row.get("store_name"),
            "is_online": bool(row.get("is_online")),
            "store_type": row.get("store_type"),
            "_gold_processed_at": processed_at,
        }
        for row in sorted(silver["stores"], key=lambda item: item["store_id"])
    ]
    dim_date = [
        {
            "date_id": row["date_id"],
            "date": row["date"],
            "year": row.get("year"),
            "quarter": row.get("quarter"),
            "month": row.get("month"),
            "month_name": row.get("month_name"),
            "day": row.get("day"),
            "day_of_week": row.get("day_of_week"),
            "week": row.get("week"),
            "is_weekend": bool(row.get("is_weekend")),
            "_gold_processed_at": processed_at,
        }
        for row in sorted(silver["dates"], key=lambda item: item["date_id"])
    ]
    dim_category = [
        {
            "category_id": row["category_id"],
            "category_name": row.get("category_name"),
            "type_id": row.get("type_id"),
            "type_name": row.get("type_name"),
            "_gold_processed_at": processed_at,
        }
        for row in sorted(
            (
                row
                for row in silver.get("product_categories", [])
            ),
            key=lambda item: (item["category_id"], item["type_id"]),
        )
    ]
    if not dim_category:
        # fall back to category list if hierarchy table is unavailable
        dim_category = [
            {
                "category_id": row["category_id"],
                "category_name": row.get("category_name"),
                "type_id": None,
                "type_name": None,
                "_gold_processed_at": processed_at,
            }
            for row in sorted(silver["categories"], key=lambda item: item["category_id"])
        ]
    fact_sales, sales_failed = build_fact_sales(
        silver["order_items"], orders_by_id, products_by_id, processed_at
    )
    fact_orders, order_failed = build_fact_orders(
        fact_sales, orders_by_id, processed_at
    )
    fact_inventory, inventory_failed = build_fact_inventory(
        silver["inventory"], products_by_id, stores_by_id, processed_at
    )
    sales_by_product, product_failed = build_sales_by_product(
        fact_sales, products_by_id, categories_by_id, processed_at
    )
    sales_by_category, category_failed = build_sales_by_category(
        fact_sales, categories_by_id, processed_at
    )
    sales_by_store, store_failed = build_sales_by_store(
        fact_sales, stores_by_id, processed_at
    )
    sales_by_month, month_failed = build_sales_by_month(fact_sales, processed_at)
    inventory_summary = [
        {
            **row,
            "store_name": stores_by_id.get(
                _int(row.get("store_id"), -1), {}
            ).get("store_name"),
            "product_name": products_by_id.get(
                _int(row.get("product_id"), -1), {}
            ).get("product_name"),
            "category_name": categories_by_id.get(
                _int(row.get("category_id"), -1), {}
            ).get("category_name"),
        }
        for row in fact_inventory
    ]
    metrics = build_metrics_overview(fact_orders, fact_inventory, processed_at)

    dq = [
        _dq_row(
            run_id,
            "gold",
            "fact_sales",
            "orphan_sales_rows",
            "Every sale joins an order and product",
            "error",
            len(silver["order_items"]),
            sales_failed,
            processed_at,
        ),
        _dq_row(
            run_id,
            "gold",
            "fact_orders",
            "orphan_order_rows",
            "Every fact order joins a Silver order",
            "error",
            len({row["order_id"] for row in fact_sales}),
            order_failed,
            processed_at,
        ),
        _dq_row(
            run_id,
            "gold",
            "fact_inventory",
            "orphan_inventory_rows",
            "Every inventory fact joins a Silver store and product",
            "error",
            len(silver["inventory"]),
            inventory_failed,
            processed_at,
        ),
        _dq_row(
            run_id,
            "gold",
            "sales_by_product",
            "unknown_product",
            "Dimension join completeness",
            "error",
            len(fact_sales),
            product_failed,
            processed_at,
        ),
        _dq_row(
            run_id,
            "gold",
            "sales_by_category",
            "unknown_category",
            "Dimension join completeness",
            "error",
            len(fact_sales),
            category_failed,
            processed_at,
        ),
        _dq_row(
            run_id,
            "gold",
            "sales_by_store",
            "unknown_store",
            "Dimension join completeness",
            "error",
            len(fact_sales),
            store_failed,
            processed_at,
        ),
        _dq_row(
            run_id,
            "gold",
            "sales_by_month",
            "monthly_aggregation",
            "Monthly aggregation and year-over-year calculation",
            "error",
            len(fact_sales),
            month_failed,
            processed_at,
        ),
    ]
    gold_tables = {
        "dim_customer": dim_customer,
        "dim_product": dim_product,
        "dim_store": dim_store,
        "dim_date": dim_date,
        "dim_category": dim_category,
        "fact_sales": fact_sales,
        "fact_orders": fact_orders,
        "fact_inventory": fact_inventory,
        "sales_by_product": sales_by_product,
        "sales_by_category": sales_by_category,
        "sales_by_store": sales_by_store,
        "sales_by_month": sales_by_month,
        "inventory_summary": inventory_summary,
        "metrics_overview": metrics,
        "dq_results": dq,
    }
    total = _write_layer(catalog, "zava_gold", gold_tables)
    return total, len(dq)


def _sanitized(text: str, password: str) -> str:
    return text.replace(password, "[REDACTED]") if password else text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layer", choices=["silver", "gold"], required=True)
    args = parser.parse_args(argv)
    run_id = os.environ.get("ZAVA_TRANSFORM_RUN_ID") or f"zava-{args.layer}-{uuid.uuid4().hex[:8]}"
    try:
        catalog = _catalog()
        if args.layer == "silver":
            total, checks = run_silver(catalog, run_id)
            marker = "ZAVA-SILVER-OK"
        else:
            total, checks = run_gold(catalog, run_id)
            marker = "ZAVA-GOLD-OK"
        message = (
            f"{marker} rows={total} dq_checks={checks} "
            f"layer=zava_{args.layer} run_id={run_id}"
        )
        print(message, flush=True)
        _emit_log(message, attrs={"layer": args.layer, "rows": total, "dq_checks": checks})
        return 0
    except Exception as exc:  # noqa: BLE001 - fail closed with redacted detail
        detail = str(exc)[-500:]
        print(
            f"ZAVA-TRANSFORM-FAILED layer={args.layer} "
            f"error={exc.__class__.__name__} detail={detail}",
            flush=True,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
