# Query cookbook

These queries run through [Kyuubi](kyuubi.md). They are read-only
recipes; adapt the time windows to your data.

## Inventory and row counts

```sql
SHOW DATABASES;

SELECT 'bronze' AS layer, COUNT(*) AS rows FROM unity.bronze.trips
UNION ALL
SELECT 'lambda', COUNT(*) FROM unity.lambda.trips
UNION ALL
SELECT 'kappa', COUNT(*) FROM unity.kappa.trips
UNION ALL
SELECT 'kappa_flink', COUNT(*) FROM unity.kappa_flink.trips;
```

## Vendor revenue

```sql
SELECT vendor_id,
       COUNT(*) AS trips,
       ROUND(SUM(fare_amount), 2) AS revenue,
       ROUND(AVG(trip_distance), 2) AS avg_distance
FROM unity.lambda.trips
GROUP BY vendor_id
ORDER BY revenue DESC;
```

## Latest trips and freshness

```sql
SELECT pickup_datetime, dropoff_datetime, vendor_id, fare_amount
FROM unity.kappa.trips
ORDER BY pickup_datetime DESC
LIMIT 20;
```

```sql
SELECT MAX(pickup_datetime) AS latest_event,
       COUNT(*) AS rows
FROM unity.kappa.trips;
```

Column names vary by pipeline version. Inspect the table first with
`DESCRIBE TABLE unity.kappa.trips` if a query fails.

## Three-way reconciliation

```sql
SELECT run_ts,
       bronze_rows,
       lambda_rows,
       kappa_rows,
       flink_rows,
       kappa_vs_bronze,
       flink_vs_bronze
FROM unity.ops.reconciliation
ORDER BY run_ts DESC
LIMIT 10;
```

The ratios compare streaming output with the Bronze baseline. Spark and Flink
have different JSON handling for malformed input; read the ratios with the
caveat in
[DEC-DP-010](../../../decisions.md#dec-dp-010-controlled-lambdakappa-comparison-and-log-retention).

## BI export

```sql
SELECT *
FROM unity.exports.trips_by_vendor
ORDER BY revenue DESC;
```

The export is registered through the catalog with a data-product contract
(owner, freshness SLA, schema version and classification). See
[DEC-DP-015](../../../decisions.md#dec-dp-015-per-table-data-product-contracts).

## Telemetry

```sql
SELECT topic, COUNT(*) AS events
FROM unity.obs.logs
GROUP BY topic
ORDER BY events DESC;
```

```sql
SELECT topic, window_start, events
FROM unity.obs.rollup_logs
ORDER BY window_start DESC
LIMIT 20;
```

```sql
SELECT *
FROM unity.obs.metrics
LIMIT 20;
```

Telemetry envelopes are JSON strings in the landing tables. Use Spark SQL JSON
functions if you need fields:

```sql
SELECT get_json_object(envelope, '$.service.name') AS service,
       COUNT(*) AS events
FROM unity.obs.logs
GROUP BY service
ORDER BY events DESC;
```

## Quarantine

```sql
SELECT COUNT(*) AS quarantined
FROM unity.quarantine.trips;
```

```sql
SELECT *
FROM unity.quarantine.trips
LIMIT 20;
```

## Bi-temporal HTTP queries

The serving API exposes transaction-time and valid-time queries over HTTP:

```bash
curl -s http://127.0.0.1:8002/bitemporal/snapshots | jq
curl -s 'http://127.0.0.1:8002/bitemporal/summary?valid_from=2026-01-01T00:00:00Z&valid_to=2026-01-02T00:00:00Z' | jq
```

The `as_of` parameter selects the latest Iceberg snapshot at or before that
transaction time. See
[DEC-DP-021](../../../decisions.md#dec-dp-021-bi-temporal-serving-view-valid-time-vs-transaction-time).

## Tips

- Use `LIMIT` while exploring; table scans can be large.
- Qualify names as `unity.<namespace>.<table>`.
- Do not run DDL or DML unless you are deliberately changing platform state.
- For product-building queries, start from the
  [building products guide](../../../start/building-products.md).
