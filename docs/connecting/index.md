# Connecting to data sources

DBCode is the documented direct-access client for the platform. It speaks
PostgreSQL, HiveServer2/Thrift and Kafka natively. The platform's Iceberg REST
catalog is **not** directly supported by DBCode's Iceberg connector, so table
access goes through the SQL gateways.

## Connection matrix

| Data source | DBCode driver | Host and port | Authentication | Use it for |
| :--- | :--- | :--- | :--- | :--- |
| [Kyuubi SQL gateway](../domains/compute/guides/kyuubi.md) | Apache Hive | `127.0.0.1:10009` | **Plain** (SASL/PLAIN); user `anonymous`, no password | **Primary governed SQL**: managed Iceberg tables and `exports.*` |
| [Unity Catalog metastore](../domains/catalog/guides/uc-postgres.md) | PostgreSQL | `127.0.0.1:5432` | `UCDB_USER` / `UCDB_PASSWORD` from `compose/.env` | Read-only catalog metadata inspection |
| [Kafka](../domains/streaming/guides/kafka.md) | Apache Kafka | `127.0.0.1:9094` | None | Topic browsing, message inspection, test produces |
| [Local Parquet](../domains/storage/guides/parquet.md) | Parquet file | `data/lakehouse/dbcode/` | None | Inspecting a downloaded export |
| Spark Thrift Server | Apache Hive | `127.0.0.1:10000` | None | Alternative single-tenant SQL path; Spark 4.1, Unity Catalog configured (select database `kappa`) |
| Supabase PostgreSQL | PostgreSQL | `127.0.0.1:54322` (session) / `54324` (transaction) | User `postgres.data-platform`, password `SUPABASE_DB_PASSWORD` | Application backend database through Supavisor; see [Lineage and Supabase](../domains/serving/guides/lineage-supabase.md) |

!!! warning "No TLS or SASL in the reference phase"
    These listeners are bound to loopback and have no authentication. Do not
    expose them. The IdP phase (DEC-DP-018) adds identity; TLS remains an
    upgrade path.

## Which path should I use?

- **I want to query tables, build a report or explore joins** → use
  [Kyuubi](../domains/compute/guides/kyuubi.md). It serves the governed catalog, including the
  `exports.*` tables.
- **I want to inspect catalog metadata or grants** → use the
  [Unity Catalog PostgreSQL metastore](../domains/catalog/guides/uc-postgres.md), read-only.
- **I want to see raw events, consumer groups or produce a test message** →
  use [Kafka](../domains/streaming/guides/kafka.md).
- **I want to open a specific Parquet file** → download an export with
  `bash compose/init/storage/download-parquet.sh`, then use the [Parquet viewer](../domains/storage/guides/parquet.md);
  remember it bypasses the catalog.
- **I want to use the single-tenant Spark JDBC path** → the Spark 4.1 Thrift
  Server on `127.0.0.1:10000` is configured against the Unity Catalog Iceberg
  REST surface with the read-only serving token; connect to database `kappa`
  for governed tables. Use Kyuubi as the primary multi-tenant path and for the
  external `exports.*` tables.

## Connection records for agents

The same content is available to the documentation MCP as a structured,
secret-free catalog. Ask an agent connected to the MCP for
`list_data_sources` or `get_connection_recipe` to get the driver, endpoint,
environment-variable names and caveats in one response.

## Common settings

| Setting | Value |
| :--- | :--- |
| Host | `127.0.0.1` (not a container service name) |
| SSL / TLS | Off for the reference phase |
| SSH tunnel | Not needed; all ports are loopback |
| Credentials file | `compose/.env` (git-ignored) |
