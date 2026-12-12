# Cube Core and Metabase

Cube Core is the platform's BI semantic layer. Metabase is the BI application
that queries Cube. The reference path is:

```text
Metabase  →  Cube Postgres SQL API  →  DuckDB/HTTPFS  →  governed BI snapshots
```

Cube does **not** connect directly to Kyuubi in the reference. The Cube
Hive/SparkSQL driver was tested and is incompatible with the current Kyuubi
Thrift stack (`InputBufferUnderrunError`); direct lakehouse access is the
planned upgrade path (see DEC-DP-025). Cube reads two purpose-built BI
snapshots instead:

- `s3://lakehouse/platform/bi/trips/latest.parquet` — trip-level TLC snapshot
- `s3://lakehouse/platform/exports/trips_by_vendor/data/*.parquet` — governed
  vendor-revenue export

## URLs and ports

| Service | URL | Notes |
| :--- | :--- | :--- |
| Cube API | <http://127.0.0.1:14000> | REST/GraphQL API |
| Cube SQL API | `127.0.0.1:15432` | Postgres protocol; database `cube` |
| Metabase | <http://127.0.0.1:13001> | Reports and Metabot |

## Start

Prerequisite: the BI snapshots must be populated. Run the platform app
verification once (`bash verify-apps.sh`) or the export publisher.

```bash
cd compose
docker compose --profile apps --profile compute up -d metabase
bash setup-metabase.sh
bash setup-metabase-reports.sh
```

`setup-metabase.sh` initialises Metabase, creates the admin account from
`compose/.env`, and adds the Cube database. `setup-metabase-reports.sh` creates
the TLC saved questions and the **TLC Trip Analytics** dashboard.

The setup and verification scripts use `jq` on the host.

## Cube model

The model lives in [`apps/cube/model/`](https://github.com/PaulKirwan/data-platform/tree/main/apps/cube/model).

| Cube | Source | Measures | Dimensions |
| :--- | :--- | :--- | :--- |
| `trips` | trip-level BI snapshot | count, revenue, average fare, average distance, total distance | vendor, pickup time, pickup/dropoff zone, passenger count, trip distance |
| `vendor_revenue` | governed vendor export | trips, revenue, average distance | vendor |

Query them through the Cube SQL API:

```sql
SELECT vendor_id,
       MEASURE(trips.count) AS trips,
       MEASURE(trips.revenue) AS revenue
FROM trips
GROUP BY 1
ORDER BY 2 DESC;
```

```sql
SELECT date_trunc('day', pickup_datetime) AS day,
       MEASURE(trips.count) AS trips
FROM trips
GROUP BY 1
ORDER BY 1;
```

`MEASURE()` is Cube SQL, not vanilla PostgreSQL.

## Metabase reports

`setup-metabase-reports.sh` creates these saved questions in Metabase:

| Report | Visualization |
| :--- | :--- |
| TLC — Trips by vendor | bar |
| TLC — Revenue by vendor | bar |
| TLC — Daily trip volume | line |
| TLC — Daily revenue | line |
| TLC — Top pickup zones | bar |
| TLC — Vendor performance | table |

It also creates the **TLC Trip Analytics** dashboard with those six cards.
The script is idempotent: it matches questions and the dashboard by name and
preserves existing dashcards.

## AI features through the LLM gateway

Metabase's AI features (Metabot and SQL generation) use the external
**Workbench Model Gateway** from `local-ai-tools`, not a direct provider key.
Metabase sees the gateway as an OpenAI-compatible **vLLM** provider.

| Setting | Value |
| :--- | :--- |
| Provider | vLLM |
| Base URL | `http://host.docker.internal:8699/v1` |
| API key | `LLM_GATEWAY_TOKEN` (the Workbench gateway token) |
| Default model | `vllm/deepseek-v4.1-flash` |
| Networks | `allow-private` |

Start the gateway on the host:

```bash
cd compose
bash start-llm-gateway.sh
```

The script reads `~/.workbench/gateway-token`, binds the gateway on port 8699
so the Metabase container can reach it through `host.docker.internal`, and
leaves it running. `compose/.env` holds `LLM_GATEWAY_TOKEN`,
`LLM_GATEWAY_URL` and `METABASE_LLM_MODEL`. The token is never committed. Keep
the gateway on a trusted workstation network.

Verify the connection:

```bash
bash verify-metabase-ai.sh
```

The script checks that Metabase lists the gateway model and that the provider
is usable. Then open Metabot in Metabase and ask a question about the TLC
dashboard, for example: *"Which vendor has the highest revenue, and how did
daily trip volume change?"*

## Credentials

Read these from `compose/.env`; placeholders live in `.env.example`.

| Variable | Used for |
| :--- | :--- |
| `CUBE_SQL_USER` / `CUBE_SQL_PASSWORD` | Metabase → Cube SQL API |
| `METABASE_DB_USER` / `METABASE_DB_PASSWORD` / `METABASE_DB_NAME` | Metabase application database |
| `METABASE_ADMIN_EMAIL` / `METABASE_ADMIN_PASSWORD` | Metabase admin login |
| `LAKEHOUSE_ROOT_USER` / `LAKEHOUSE_ROOT_PASSWORD` | Cube → S3-compatible snapshots |
| `LLM_GATEWAY_TOKEN` | Metabase → Workbench Model Gateway |
| `LLM_GATEWAY_URL` / `METABASE_LLM_MODEL` | Gateway endpoint and model |

## Limits

- Cube reads **BI snapshots**, not the full Iceberg catalog. Iceberg snapshot
  and obsolete-file semantics do not apply to the DuckDB Parquet reads.
- The trip snapshot is overwritten in place by the export publisher; it is not
  a governed Iceberg table.
- The Hive/SparkSQL driver is community-supported and currently incompatible
  with Kyuubi; direct lakehouse access needs a fixed driver or Trino.
- No Cube Store or pre-aggregations: Cube uses the memory cache/queue.
- Metabase setup and the TLC dashboard are automated; ad-hoc dashboards are
  created in the UI.
- The LLM gateway is external to the compose stack and must be started on the
  host. Its remote models follow the `local-ai-tools` routing/egress policy.

## Verify

```bash
cd compose
bash verify-cube-metabase.sh
bash verify-metabase-ai.sh
```

Evidence: [`docs/spikes/cube-metabase.md`](../../spikes/cube-metabase.md).
