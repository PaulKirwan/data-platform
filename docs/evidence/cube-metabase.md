# Cube Core + Metabase verification

- date: 2026-12-12
- Cube: `cubejs/cube:v1.8.39`
- Metabase: `metabase/metabase:v0.65.9.4`
- Metabase app DB: `postgres:16.9`
- Verification: `bash compose/verify/semantics/verify-cube-metabase.sh` → **7 passed, 0 failed**
- AI verification: `bash compose/verify/semantics/verify-metabase-ai.sh` → **5 passed, 0 failed**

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
API. The governed trip table contains 3,292 rows.

## TLC reports

`compose/init/analytics/setup-metabase-reports.sh` created the **TLC Trip Analytics**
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

Cube runs in production mode with the memory cache/queue and queries the
governed Iceberg catalog through Trino:

```text
Cube Trino driver  →  trino:8080  →  iceberg.lambda.trips
                                  →  iceberg.exports.trips_by_vendor
```

Trino 484 is a single-node coordinator in the `apps` profile. Its Iceberg
connector uses the Unity Catalog REST endpoint
(`http://unitycatalog:8080/api/2.1/unity-catalog/iceberg`) with warehouse
`platform`, vended credentials, the native S3 file system
(`http://lakehouse:9000`, path-style) and `iceberg.security=READ_ONLY`.
The coordinator is loopback-only at `127.0.0.1:8085` and has no
authentication in the reference phase.

Verified directly through the coordinator's `/v1/statement` API:

| Query | Result |
| :--- | :--- |
| `SHOW CATALOGS` | `iceberg`, `system` |
| `SHOW SCHEMAS FROM iceberg` | `bronze`, `exports`, `information_schema`, `kappa`, `kappa_flink`, `lambda`, … |
| `SELECT count(*) FROM iceberg.lambda.trips` | 3,292 |
| Cube SQL `trips.count` | 3,286 (null vendor/timestamp rows excluded by the cube) |
| Cube SQL `vendor_revenue.revenue` | 3 vendor rows |

Cube's Trino driver connects to `trino:8080`, catalog `iceberg`, schema
`lambda`. The model SQL uses fully qualified table names
(`iceberg.lambda.trips`, `iceberg.exports.trips_by_vendor`). The previous
DuckDB/Parquet snapshot path is retired; `src/alembic_platform/compute/pipelines/exports.py` keeps
publishing `exports.trips_by_vendor` for the governed contract and other
consumers.

## Cube Hive driver finding

The Hive/SparkSQL driver was tested against Kyuubi for Hive IDL versions
2.1.1, 2.2.3 and 2.3.4. Every query crashed the Cube process with:

```text
InputBufferUnderrunError
    at TBufferedTransport.ensureAvailable
    ...
    at @cubejs-backend/hive-driver/src/TSaslTransport.js
```

The driver is community-supported and deprecated and is retired from the
reference path. Trino is the supported direct-lakehouse path (DEC-DP-025
amendment); Kyuubi remains the Spark SQL and DBCode endpoint.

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
- A real Metabot turn (`POST /api/metabot/agent-streaming`) streamed a
  `text-delta`, finished with `[DONE]`, and reported
  `usageByModel["vllm/deepseek-v4.1-flash"]`.

The gateway itself runs on the host (`local-ai-tools`, port 8699) and is not a
compose service; `compose/verify/semantics/verify-metabase-ai.sh` exercises the Metabase side
of the connection. The gateway is started with `compose/init/agents/start-llm-gateway.sh`,
logs to `~/.workbench/gateway-compose.log`, and must be restarted after a
reboot. Token rotation and supervision are documented in
`docs/domains/semantics/guides/cube-metabase.md`.

## Backup and restore

The Metabase application database under `data/metabase/` is covered by a
logical backup/restore drill. `scripts/operations/drill.sh` drill 7:

1. runs `pg_dump -Fc` on the live Metabase database;
2. creates the `metabase_restore_check` scratch database;
3. restores the dump with `pg_restore --no-owner --no-privileges`;
4. asserts that the **TLC Trip Analytics** dashboard is present;
5. drops the scratch database.

The live database is not modified. Latest drill: **11 passed, 0 failed**.
The dump/restore commands and token-rotation procedure are in
`docs/domains/semantics/guides/cube-metabase.md`.

## Known limits

- Trino is single-node, loopback-only, read-only and unauthenticated in the
  reference phase; it is not a public endpoint.
- No Cube Store or pre-aggregations; memory cache only.
- Metabase setup and reports are automated with credentials from
  `compose/.env`; change the placeholders outside loopback.
- The LLM gateway is external and must be started on the host. Its remote model
  routing follows the `local-ai-tools` egress policy.
