# Zava Gold reporting semantic model and Grafana Cube SQL datasource

- date: 2026-12-20
- scope: `SYS-DATA-PLATFORM.CNT-CUBE.CMP-MODEL`,
  `SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DASHBOARDS`, `REL-GRAFANA-CUBE-01`,
  `DP-T-020`, `DEC-DP-037`
- cube models: `zava_sales`, `zava_inventory`
- datasource: Grafana `Cube SQL` (uid `cube-sql`, PostgreSQL `cube:15432/cube`)

## Behaviour

`zava_sales` joins `iceberg.zava_gold.fact_sales` to `dim_store`, `dim_product`,
`dim_category` (on category + type to avoid hierarchy fan-out) and `dim_date`,
exposing measures `net_sales`, `gross_sales`, `gross_profit`, `gross_margin`,
`units_sold`, `order_count` and `average_order_value`, plus report dimensions
`store`/`store_name`, `is_online`, `store_type`, `product`/`product_name`,
`category`/`category_name`, `type_name`, `month`, `year`, `order_date` and
supporting identifiers.

`zava_inventory` joins `fact_inventory` to store/product/category dimensions,
exposing `inventory_quantity`, `inventory_value`, `product_count` and inventory
dimensions. Grafana file-provisions the `cube-sql` PostgreSQL datasource through
`src/alembic_platform/observability/grafana/provisioning/datasources/datasources.yaml`
using compose environment variables `CUBE_SQL_USER`/`CUBE_SQL_PASSWORD`.

## Live verification

| Check | Result |
| :--- | :--- |
| Unit tests (`tests/analytics/test_zava_reporting_model.py`) | 2 passed |
| Host tests | 97 passed / 109 skipped |
| Trino Gold schemas | `iceberg.zava_gold` readable after refreshing expired UC service tokens |
| Cube `zava_sales` totals | net_sales 46,184,647.52; gross_profit 14,534,094.12; order_count 197,665; units_sold 670,351; AOV 233.65; gross_margin 0.3147 |
| Cube `zava_sales` by store | Zava Retail Online 13,026,455.73; Seattle 12,926,498.11; Bellevue 8,541,980.97 |
| Cube `zava_inventory` totals | inventory_value 189,464,206.01; inventory_quantity 3,953,408 |
| Grafana datasource | `Cube SQL` uid `cube-sql`, type postgres, url `cube:15432`, database `cube` |
| Control-plane report validation | `POST /api/v1/workspaces/.../reports/validate` HTTP 200 with 8-panel Zava Executive Sales definition/preview; Bronze/Silver dataset rejected HTTP 422 |
| Zava Playwright Test 12 | PASS live on control-plane v1.2.7 |

## Limits

- Grafana report panels/filter variables query the registered Cube models; new
  Gold subjects require platform-owned Cube model additions.
- Cube/Grafana credentials remain local compose placeholders outside Git.
