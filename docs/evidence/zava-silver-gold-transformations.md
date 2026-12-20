# Zava Silver/Gold transformation jobs and control-plane trigger

- date: 2026-12-20
- scope: `SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`,
  `SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER`, `DP-T-019`, `DEC-DP-036`
- jobs: `zava_silver_transformation` (02:15 UTC), `zava_gold_transformation` (02:30 UTC)
- script: `src/alembic_platform/streaming/ingest/zava_transformations.py`
- trigger: control-plane `GET/POST /api/v1/workspaces/{workspaceId}/transformations`
  and Workspace **Transformations** dialog

## Behaviour

Silver reads `platform.zava_bronze.*`, standardises types, validates primary
and foreign keys, flags future-dated orders, coalesces null discounts,
excludes `rls_user_id`, preserves source identifiers and writes
`platform.zava_silver.{categories,customers,dates,inventory,order_items,orders,product_categories,product_types,products,stores}` plus `dq_results`.
Gold reads Silver, builds `dim_customer`, `dim_product`, `dim_store`,
`dim_date`, `dim_category`, `fact_sales`, `fact_orders`, `fact_inventory`,
metric tables `metrics_overview`, `sales_by_product`, `sales_by_category`,
`sales_by_store`, `sales_by_month`, `inventory_summary`, and `dq_results`.
Transformation code is platform-owned/versioned; the control plane triggers
registered jobs with rationale/audit and stores durable run history.

## Live verification

| Check | Result |
| :--- | :--- |
| Unit tests (`tests/streaming/test_zava_bronze.py`, `test_zava_transformations.py`) | 7 passed |
| Dagster inventory | `zava_silver_transformation`, `zava_gold_transformation` and their schedules registered |
| Silver job | `RUN_SUCCESS`; 11 tables incl. `dq_results`; 668,485 rows |
| Silver tables | customers 50,000; products 424; product_categories/product_types 89; stores 8; orders 197,665; order_items 414,241; inventory 3,392; dates 2,557 |
| Silver DQ | 11 checks: all `valid_records` pass; `orders.future_order_dates` warn 1,032 rows (flagged, not dropped) |
| Gold job | `RUN_SUCCESS`; 15 tables incl. `dq_results`; 672,309 rows |
| Gold facts/dims | fact_sales 414,241; fact_orders 197,665; fact_inventory 3,392; dim_customer 50,000; dim_product 424; dim_store 8; dim_date 2,557; dim_category 89 |
| Gold metrics | gross_sales 47,259,521.73; net_sales 46,184,647.52; units_sold 670,351; order_count 197,665; AOV 233.65; gross_profit 14,534,094.12; gross_margin 0.3147; inventory_quantity 3,953,408; inventory_value 189,464,206.01 |
| Gold DQ | 7 checks all pass (no orphan rows, monthly aggregation) |
| Control-plane UI trigger | Silver and Gold POST `/transformations` HTTP 201, Dagster runs `SUCCESS`, `transformation_runs` persisted; Zava Playwright Test 09 PASS live |

## Limits

- Silver/Gold rules target the Zava retail model; other domains require
  platform-authored transformation jobs.
- Future-dated orders are flagged in Silver (`is_future_order`) and counted as
  a warning DQ result rather than dropped.
