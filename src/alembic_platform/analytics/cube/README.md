# Cube Core model

Cube Core is the BI-serving semantic layer over the platform's governed Iceberg
tables. It connects through Trino (official Cube Trino driver) and exposes cubes
through the REST API and the Postgres-protocol SQL API.

| Cube | Source | Purpose |
| :--- | :--- | :--- |
| `trips` | `iceberg.lambda.trips` | Trip-level TLC analytics: volume, revenue, fare, distance, vendor/zones/time |
| `vendor_revenue` | `iceberg.exports.trips_by_vendor` | Governed vendor-revenue export with a data-product contract |
| `zava_sales` | `iceberg.zava_gold.fact_sales` + store/product/category/date dims | Zava Gold sales measure/dimension model for governed reports |
| `zava_inventory` | `iceberg.zava_gold.fact_inventory` + store/product/category dims | Zava Gold inventory quantity/value model for governed reports |

Trino uses the Unity Catalog Iceberg REST endpoint with vended credentials and
is restricted to `READ_ONLY`. Cube no longer reads DuckDB/Parquet snapshots;
the direct lakehouse path is the reference.

## Model conventions

- YAML files live under `model/cubes/`.
- Measures that overlap an Ossie metric must use the same definition; review
  them against `src/alembic_platform/semantics/models/` (DEC-DP-025).
- The Hive/SparkSQL driver is community-supported and currently incompatible
  with Kyuubi; Trino is the supported direct-lakehouse path.
- No pre-aggregations in the reference: Cube uses the memory cache/queue and
  no Cube Store. Add a Cube Store if latency demands it.

## Query examples

```sql
-- Cube SQL API, Postgres protocol
SELECT vendor_id, MEASURE(trips.count) AS trips
FROM trips
GROUP BY 1
ORDER BY trips DESC;
```

```sql
SELECT date_trunc('day', pickup_datetime) AS day,
       MEASURE(trips.revenue) AS revenue
FROM trips
GROUP BY 1
ORDER BY 1;
```

```sql
SELECT vendor_id, MEASURE(vendor_revenue.revenue) AS revenue
FROM vendor_revenue
GROUP BY 1
ORDER BY revenue DESC;
```

The REST API is at `http://127.0.0.1:14000/cubejs-api/v1`; the SQL API is at
`127.0.0.1:15432` (database `cube`, user `CUBE_SQL_USER`). Grafana provisions
the `cube-sql` PostgreSQL datasource against this same SQL API for control-plane
governed report dashboards (`docs/evidence/zava-reporting.md`).

## Metabase reports

`compose/init/analytics/setup-metabase-reports.sh` creates six saved questions and the
**TLC Trip Analytics** dashboard from these cubes. See
`docs/domains/semantics/guides/cube-metabase.md`.
