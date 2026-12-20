from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CUBE_MODELS = ROOT / "src" / "alembic_platform" / "analytics" / "cube" / "model" / "cubes"
GRAFANA_DATASOURCES = (
    ROOT
    / "src"
    / "alembic_platform"
    / "observability"
    / "grafana"
    / "provisioning"
    / "datasources"
    / "datasources.yaml"
)
COMPOSE = ROOT / "compose" / "docker-compose.yml"


def test_zava_gold_cube_models_expose_report_measures_and_dimensions():
    zava_sales = yaml.safe_load((CUBE_MODELS / "zava_sales.yml").read_text())
    cubes = {cube["name"]: cube for cube in zava_sales["cubes"]}
    assert "zava_sales" in cubes
    sales = cubes["zava_sales"]
    assert "iceberg.zava_gold.fact_sales" in sales["sql"]
    assert "iceberg.zava_gold.dim_store" in sales["sql"]
    measures = {item["name"] for item in sales["measures"]}
    assert {
        "net_sales",
        "gross_sales",
        "gross_profit",
        "gross_margin",
        "units_sold",
        "order_count",
        "average_order_value",
    } <= measures
    dimensions = {item["name"] for item in sales["dimensions"]}
    assert {
        "store",
        "store_name",
        "is_online",
        "store_type",
        "product",
        "product_name",
        "category",
        "category_name",
        "type_name",
        "month",
        "year",
        "order_date",
    } <= dimensions

    zava_inventory = yaml.safe_load((CUBE_MODELS / "zava_inventory.yml").read_text())
    inventory = {cube["name"]: cube for cube in zava_inventory["cubes"]}["zava_inventory"]
    assert "iceberg.zava_gold.fact_inventory" in inventory["sql"]
    assert {"inventory_quantity", "inventory_value"} <= {
        item["name"] for item in inventory["measures"]
    }
    assert {"store", "store_name", "product", "product_name", "category", "category_name"} <= {
        item["name"] for item in inventory["dimensions"]
    }


def test_grafana_provisions_cube_sql_datasource_and_compose_wires_credentials():
    provisioning = yaml.safe_load(GRAFANA_DATASOURCES.read_text())
    datasources = {item["name"]: item for item in provisioning["datasources"]}
    cube = datasources["Cube SQL"]
    assert cube["uid"] == "cube-sql"
    assert cube["type"] == "postgres"
    assert cube["url"] == "cube:15432"
    assert cube["database"] == "cube"
    assert cube["user"] == "${CUBE_SQL_USER}"
    assert cube["secureJsonData"]["password"] == "${CUBE_SQL_PASSWORD}"

    compose = yaml.safe_load(COMPOSE.read_text())
    grafana_env = compose["services"]["grafana"]["environment"]
    assert any("CUBE_SQL_USER" in str(item) for item in grafana_env)
    assert any("CUBE_SQL_PASSWORD" in str(item) for item in grafana_env)
