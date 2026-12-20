# Kyuubi SQL gateway

Kyuubi is the primary direct SQL path. It authenticates clients, serves
HiveServer2/Thrift on `127.0.0.1:10009`, and routes sessions to pooled Spark SQL
engines configured against the Unity Iceberg catalog.

## Connect

| Field | Value |
| :--- | :--- |
| DBCode type | Apache Hive |
| Host | `127.0.0.1` |
| Port | `10009` |
| Database | Leave empty (recommended); the SQL examples use fully qualified names |
| Authentication | **Plain** (SASL/PLAIN) |
| Username | `anonymous` |
| Password | Leave empty |
| Protocol version | V10; use V7 only if the handshake fails |
| Transport | TCP (binary) |

JDBC URL equivalents:

```text
jdbc:hive2://127.0.0.1:10009/;user=anonymous
jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=PLAIN
```

Do **not** use `auth=noSasl` or DBCode's **None** authentication option.
Kyuubi 1.9 defaults to `kyuubi.authentication=NONE`, which uses SASL/PLAIN.
A NOSASL client is rejected with
`TSaslNegotiationException: Invalid status -128`.

The first query after a restart starts a Spark engine and can take 30–90
seconds. Subsequent queries in the same session are fast.

## What you can query

The Kyuubi engine sets `spark.sql.defaultCatalog=unity`. The platform
namespaces are:

| Namespace | Table | What it holds |
| :--- | :--- | :--- |
| `unity.bronze` | `trips` | The durable raw trip log loaded from TLC data |
| `unity.lambda` | `trips` | Batch + speed-layer Silver/Gold view |
| `unity.kappa` | `trips` | Streaming-only view served from the event log |
| `unity.kappa_flink` | `trips` | Flink streaming comparison output |
| `unity.exports` | `trips_by_vendor` | BI-facing external export with a data-product contract |
| `unity.obs` | `logs`, `metrics`, `traces`, `audit` | Platform telemetry landed from Kafka |
| `unity.obs` | `rollup_logs` | Pre-aggregated telemetry |
| `unity.ops` | `reconciliation` | Three-way lambda/kappa/Flink comparison metrics |
| `unity.quarantine` | `trips` | Malformed events with DQ metadata |

## First queries

```sql
SHOW DATABASES;

USE unity.bronze;
SHOW TABLES;

SELECT COUNT(*) AS rows FROM unity.bronze.trips;
```

```sql
SELECT vendor_id,
       COUNT(*) AS trips,
       ROUND(SUM(fare_amount), 2) AS revenue
FROM unity.lambda.trips
GROUP BY vendor_id
ORDER BY revenue DESC;
```

```sql
SELECT *
FROM unity.kappa.trips
ORDER BY pickup_datetime DESC
LIMIT 20;
```

```sql
SELECT *
FROM unity.exports.trips_by_vendor;
```

```sql
SELECT run_ts, bronze_rows, lambda_rows, kappa_rows, flink_rows,
       kappa_vs_bronze, flink_vs_bronze
FROM unity.ops.reconciliation
ORDER BY run_ts DESC
LIMIT 10;
```

More recipes are in the [query cookbook](cookbook.md).

## Read-only discipline

The reference Kyuubi endpoint has no authentication and no read-only
principal. Use `SELECT` for exploration. Do not run `INSERT`, `UPDATE`,
`DELETE`, `DROP`, `ALTER`, `TRUNCATE` or `MERGE` unless you are deliberately
changing the platform.

The governed table writes are performed by the platform's Spark jobs; a client
that writes directly can create snapshots the reconciliation and maintenance
jobs do not expect.

## Experimental Flink SQL session

Kyuubi can front an experimental Flink SQL engine (embedded local mode) using
a JDBC session property. The kappa production path remains the Flink 1.20.5
cluster; the experimental front uses a Flink 1.19.2 distribution because
Kyuubi 1.9 supports Flink 1.16-1.19:

```bash
docker exec data-platform-kyuubi-1 \
  /opt/kyuubi/apache-kyuubi-1.9.0-bin/bin/beeline \
  -u "jdbc:hive2://127.0.0.1:10009/default;user=anonymous;?kyuubi.engine.type=FLINK_SQL" \
  -e "SELECT 40+2 AS answer;"
```

## How Kyuubi fits the architecture

Kyuubi is the multi-tenant SQL gateway over pooled Spark SQL engines. It
serves catalog-managed tables with vended credentials and the external
`exports.*` tables. The Spark 4.1 Thrift Server is the alternative
single-tenant JDBC path (catalog-configured, database `kappa`) and backs the
semantic API's `engine=spark-thrift` execution path.

See [`L3-kyuubi.md`](../../../architecture/L3-kyuubi.md) and
[DEC-DP-019](../../../decisions.md#dec-dp-019-kyuubi-flink-and-the-metrics-store-placement).

## Troubleshooting

- **`TSaslNegotiationException: Invalid status -128`** — the client used
  NOSASL (`auth=noSasl`) against Kyuubi's SASL listener. In DBCode choose
  **Plain** authentication with user `anonymous` and an empty password; do not
  use **None**.
- **Connection refused** — Kyuubi is in the `compute` profile. Start it with
  `docker compose --profile compute up -d kyuubi`.
- **Handshake or protocol error** — switch the DBCode Hive protocol between
  V10 and V7.
- **First query times out** — the engine is starting. Retry once after the
  Kyuubi log reports the engine is ready.
- **Table not found** — qualify the name as `unity.<namespace>.<table>`.
