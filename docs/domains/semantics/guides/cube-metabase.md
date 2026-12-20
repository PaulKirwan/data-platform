# Cube Core and Metabase

Cube Core is the platform's BI semantic layer. Metabase is the BI application
that queries Cube. The reference path is:

```text
Metabase  →  Cube Postgres SQL API  →  Cube Trino driver  →  Trino  →  Iceberg REST / S3
```

Cube connects directly to the governed Iceberg catalog through Trino. The
Cube Hive/SparkSQL driver is incompatible with Kyuubi and is retired; the
DuckDB/Parquet snapshot path is also retired. Trino uses the Unity Catalog
Iceberg REST endpoint with vended credentials and is read-only (DEC-DP-025).

## URLs and ports

| Service | URL | Notes |
| :--- | :--- | :--- |
| Cube API | <http://127.0.0.1:14000> | REST/GraphQL API |
| Cube SQL API | `127.0.0.1:15432` | Postgres protocol; database `cube` |
| Trino | <http://127.0.0.1:8085> | Query UI and `/v1/statement` API; read-only, loopback-only |
| Metabase | <http://127.0.0.1:13001> | Reports and Metabot |

## Start

Prerequisite: the Iceberg tables must be populated. Run the platform app
verification once (`bash compose/verify/serving/verify-apps.sh`) or the seed/pipeline jobs.

```bash
cd compose
docker compose --profile apps --profile compute up -d trino cube metabase
bash compose/init/analytics/setup-metabase.sh
bash compose/init/analytics/setup-metabase-reports.sh
```

`trino` must be healthy before Cube starts; compose enforces this with
`depends_on`. Test the lakehouse path directly:

```bash
curl -sS -X POST http://127.0.0.1:8085/v1/statement \
  -H 'X-Trino-User: user' -H 'X-Trino-Catalog: iceberg' \
  -H 'X-Trino-Schema: lambda' \
  --data 'SELECT count(*) FROM iceberg.lambda.trips'
```

`compose/init/analytics/setup-metabase.sh` initialises Metabase, creates the admin account from
`compose/.env`, and adds the Cube database. `compose/init/analytics/setup-metabase-reports.sh` creates
the TLC saved questions and the **TLC Trip Analytics** dashboard.

The setup and verification scripts use `jq` on the host.

## Cube model

The model lives in [`src/alembic_platform/analytics/cube/model/`](https://github.com/PaulKirwan/data-platform/tree/main/src/alembic_platform/analytics/cube/model).

| Cube | Source | Measures | Dimensions |
| :--- | :--- | :--- | :--- |
| `trips` | `iceberg.lambda.trips` | count, revenue, average fare, average distance, total distance | vendor, pickup time, pickup/dropoff zone, passenger count, trip distance |
| `vendor_revenue` | `iceberg.exports.trips_by_vendor` | trips, revenue, average distance | vendor |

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

`compose/init/analytics/setup-metabase-reports.sh` creates these saved questions in Metabase:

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
bash compose/init/agents/start-llm-gateway.sh
```

The script reads `~/.workbench/gateway-token`, binds the gateway on port 8699
so the Metabase container can reach it through `host.docker.internal`, and
leaves it running. `compose/.env` holds `LLM_GATEWAY_TOKEN`,
`LLM_GATEWAY_URL` and `METABASE_LLM_MODEL`. The token is never committed. Keep
the gateway on a trusted workstation network.

Verify the connection:

```bash
bash compose/verify/semantics/verify-metabase-ai.sh
```

The script checks that Metabase lists the gateway model, that the provider is
usable, and that a real Metabot turn completes through the gateway. Then open
Metabot in Metabase and ask a question about the TLC dashboard, for example:
*"Which vendor has the highest revenue, and how did daily trip volume change?"*

### Gateway supervision and token rotation

The gateway is a host process, not a compose service. `compose/init/agents/start-llm-gateway.sh`
starts it with `nohup` and prints the PID; the log defaults to
`~/.workbench/gateway-compose.log`. It is not restarted automatically after a
reboot, so run the script again (or supervise it with your workstation's
process manager) before using Metabot.

Check it without printing the token:

```bash
set -a; . compose/.env; set +a
curl -fsS http://127.0.0.1:8699/v1/models \
  -H "Authorization: Bearer $LLM_GATEWAY_TOKEN" | jq -r '.data[].id'
tail -n 20 ~/.workbench/gateway-compose.log
```

The gateway token lives in `~/.workbench/gateway-token`; Metabase reads the
same value from `LLM_GATEWAY_TOKEN` in `compose/.env`. To rotate it:

1. Stop the running gateway (the PID printed by the start script, or the
   matching `apps/workbench/gateway` process).
2. Replace the token file using your Workbench token procedure.
3. Update `LLM_GATEWAY_TOKEN` in the git-ignored `compose/.env` without
   echoing it into shell history or logs.
4. Recreate Metabase so it picks up the new value, then start the gateway:

   ```bash
   cd compose
   docker compose -p data-platform -f docker-compose.yml --profile apps up -d --force-recreate metabase
   bash compose/init/agents/start-llm-gateway.sh
   ```

5. Run `bash compose/verify/semantics/verify-metabase-ai.sh` again.

Never commit the token, paste it into a dashboard question, or expose port
8699 beyond the host.

## Backup and restore

Metabase state lives in the dedicated PostgreSQL database under
`data/metabase/`. Take a logical dump rather than copying a live data
directory:

```bash
cd compose
set -a; . ./.env; set +a
docker compose -p data-platform -f docker-compose.yml exec -T metabase-db \
  pg_dump -U "$METABASE_DB_USER" -d "$METABASE_DB_NAME" -Fc > metabase.dump
```

Restore into a scratch database to validate a dump without touching the live
application:

```bash
docker compose -p data-platform -f docker-compose.yml exec -T metabase-db \
  psql -U "$METABASE_DB_USER" -d postgres -c "DROP DATABASE IF EXISTS metabase_restore_check WITH (FORCE);"
docker compose -p data-platform -f docker-compose.yml exec -T metabase-db \
  psql -U "$METABASE_DB_USER" -d postgres -c "CREATE DATABASE metabase_restore_check;"
docker compose -p data-platform -f docker-compose.yml exec -T metabase-db \
  pg_restore -U "$METABASE_DB_USER" -d metabase_restore_check --no-owner --no-privileges < metabase.dump
docker compose -p data-platform -f docker-compose.yml exec -T metabase-db \
  psql -U "$METABASE_DB_USER" -d metabase_restore_check -tAc \
  "SELECT count(*) FROM report_dashboard WHERE name='TLC Trip Analytics';"
```

`scripts/operations/drill.sh` drill 7 runs the same dump/restore check and asserts the TLC
dashboard is present. For a full recovery, stop Metabase and its database,
restore the dump into the application database (or restore the `data/metabase/`
bind mount from a stopped-state copy), then restart and verify `/api/health`.
Never restore over a running database.

## Credentials

Read these from `compose/.env`; placeholders live in `.env.example`.

| Variable | Used for |
| :--- | :--- |
| `CUBE_SQL_USER` / `CUBE_SQL_PASSWORD` | Metabase → Cube SQL API |
| `METABASE_DB_USER` / `METABASE_DB_PASSWORD` / `METABASE_DB_NAME` | Metabase application database |
| `METABASE_ADMIN_EMAIL` / `METABASE_ADMIN_PASSWORD` | Metabase admin login |
| `LAKEHOUSE_ROOT_USER` / `LAKEHOUSE_ROOT_PASSWORD` | Trino → S3-compatible lakehouse |
| `LLM_GATEWAY_TOKEN` | Metabase → Workbench Model Gateway |
| `LLM_GATEWAY_URL` / `METABASE_LLM_MODEL` | Gateway endpoint and model |

## Limits

- Cube queries the governed Iceberg tables through Trino; it does not connect
  directly to Kyuubi or read Parquet snapshots.
- Trino is single-node, loopback-only, read-only and has no authentication in
  the reference phase.
- No Cube Store or pre-aggregations: Cube uses the memory cache/queue.
- Metabase setup and the TLC dashboard are automated; ad-hoc dashboards are
  created in the UI.
- The LLM gateway is external to the compose stack and must be started on the
  host. Its remote models follow the `local-ai-tools` routing/egress policy.

## Verify

```bash
cd compose
bash compose/verify/semantics/verify-cube-metabase.sh
bash compose/verify/semantics/verify-metabase-ai.sh
```

Evidence: [`docs/evidence/cube-metabase.md`](../../../evidence/cube-metabase.md).
