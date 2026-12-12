# Cube Core + Metabase verification

- date: 2026-12-12
- Cube: `cubejs/cube:v1.8.39`
- Metabase: `metabase/metabase:v0.65.9.4`
- Metabase app DB: `postgres:16.9`
- Verification: `bash compose/verify-cube-metabase.sh` → **5 passed, 0 failed**
- AI verification: `bash compose/verify-metabase-ai.sh` → **4 passed, 0 failed**

## Cube + Metabase

| Check | Result |
| :--- | :--- |
| Cube API `/livez` | PASS |
| Metabase `/api/health` | PASS |
| Cube SQL API lists `trips` and `vendor_revenue` | PASS |
| Cube SQL query returns the three vendor rows | PASS |
| Metabase auto-setup and Cube connection | PASS |
| Metabase executes a Cube SQL question | PASS — 3 rows |

Example Cube SQL query:

```sql
SELECT vendor_id,
       MEASURE(trips.revenue) AS revenue
FROM trips
GROUP BY 1
ORDER BY revenue DESC;
```

Metabase `/api/dataset` returns the same rows through the Cube Postgres SQL
API. The trip-level snapshot contains 3,292 rows.

## TLC reports

`compose/setup-metabase-reports.sh` created the **TLC Trip Analytics**
dashboard (id 3) with six saved questions:

| Report | Rows on query |
| :--- | :--- |
| TLC — Trips by vendor | 3 |
| TLC — Revenue by vendor | 3 |
| TLC — Daily trip volume | 2 |
| TLC — Daily revenue | 2 |
| TLC — Top pickup zones | 10 |
| TLC — Vendor performance | 3 |

Each card was executed through `/api/card/:id/query`; all returned rows.

## Data path

Cube runs in production mode with the memory cache/queue and reads two BI
snapshots through DuckDB/HTTPFS:

```text
s3://lakehouse/platform/bi/trips/latest.parquet
s3://lakehouse/platform/exports/trips_by_vendor/data/*.parquet
```

S3 endpoint `lakehouse:9000`, path-style access, static lakehouse credentials
from `compose/.env`. `apps/pipelines/exports.py` overwrites the trip snapshot
on each export, so DuckDB always reads one current file. Cube reads Parquet
data, not Iceberg metadata; Iceberg snapshot semantics do not apply.

## Cube Hive driver finding

The Hive/SparkSQL driver was tested against Kyuubi for Hive IDL versions
2.1.1, 2.2.3 and 2.3.4. Every query crashed the Cube process with:

```text
InputBufferUnderrunError
    at TBufferedTransport.ensureAvailable
    ...
    at @cubejs-backend/hive-driver/src/TSaslTransport.js
```

The driver is community-supported and deprecated. The reference uses the
DuckDB/Parquet path; direct Kyuubi access remains the planned upgrade via a
fixed driver or Trino (DEC-DP-025 amendment).

## Metabase AI through the Workbench gateway

Metabase's AI provider is the external Workbench Model Gateway from
`local-ai-tools`, configured as a vLLM/OpenAI-compatible provider:

| Setting | Value |
| :--- | :--- |
| Base URL | `http://host.docker.internal:8699/v1` |
| API key | `LLM_GATEWAY_TOKEN` (gateway bearer token) |
| Default model | `vllm/deepseek-v4.1-flash` |
| Networks | `allow-private` |

Verified:

- Metabase lists the gateway's models (`deepseek-v4.1-flash`, `deepseek-v4-pro`,
  `glm-5.3`, `gpt-5.6-luna`, and others).
- The environment provider is `usable: true`.
- `MB_LLM_METABOT_PROVIDER` resolves to `vllm/deepseek-v4.1-flash`.
- `MB_METABOT_ENABLED` and `MB_AI_FEATURES_ENABLED` are true.

The gateway itself runs on the host (`local-ai-tools`, port 8699) and is not a
compose service; `compose/verify-metabase-ai.sh` verifies the Metabase side of
the connection. Metabot can now be used against the TLC dashboard.

## Known limits

- Cube reads BI snapshots, not the full Iceberg catalog.
- The trip snapshot is a disposable Parquet file, not a governed Iceberg table.
- No Cube Store or pre-aggregations; memory cache only.
- Metabase setup and reports are automated with credentials from
  `compose/.env`; change the placeholders outside loopback.
- The LLM gateway is external and must be started on the host. Its remote model
  routing follows the `local-ai-tools` egress policy.
