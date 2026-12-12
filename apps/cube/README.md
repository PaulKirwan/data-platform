# Cube Core model

Cube Core is the BI-serving semantic layer over the platform's governed BI
snapshots. It connects through DuckDB/HTTPFS and exposes cubes through the REST
API and the Postgres-protocol SQL API.

| Cube | Source | Purpose |
| :--- | :--- | :--- |
| `trips` | `s3://lakehouse/platform/bi/trips/latest.parquet` | Trip-level TLC analytics: volume, revenue, fare, distance, vendor/zones/time |
| `vendor_revenue` | `s3://lakehouse/platform/exports/trips_by_vendor/data/*.parquet` | Governed vendor-revenue export with a data-product contract |

The trip snapshot is written by `apps/pipelines/exports.py` and overwritten in
place on each run, so DuckDB reads exactly one current file. It is a disposable
BI snapshot, not an Iceberg table.

## Model conventions

- YAML files live under `model/cubes/`.
- Measures that overlap an Ossie metric must use the same definition; review
  them against `apps/semantic/models/` (DEC-DP-025).
- The Hive/SparkSQL driver is community-supported and currently incompatible
  with Kyuubi. Keep the model SQL portable so the connection can move to Trino
  or a fixed driver later.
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
`127.0.0.1:15432` (database `cube`, user `CUBE_SQL_USER`).

## Metabase reports

`compose/setup-metabase-reports.sh` creates six saved questions and the
**TLC Trip Analytics** dashboard from these cubes. See
`docs/user/analytics/cube-metabase.md`.
