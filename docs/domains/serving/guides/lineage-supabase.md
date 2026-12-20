# Lineage and Supabase

The `apps` profile includes two additions beyond analytics and BI:

- **OpenLineage + Marquez** captures dataset/job/run lineage from the Spark
  4.1 paths and exposes it through an API and web UI.
- **Self-hosted Supabase** provides an application-facing backend with
  PostgreSQL, PostgREST, Auth, Storage, Realtime, Edge Functions, Studio and
  an Envoy API gateway, plus a mirrored view of the Unity Catalog inventory.

Both are loopback-only in the reference phase and keep durable state under
`data/`; secrets live in `compose/.env`.

## OpenLineage and Marquez

| Service | URL | Purpose |
| :--- | :--- | :--- |
| Marquez UI | <http://127.0.0.1:13003> | Browse jobs, datasets, runs and lineage graphs |
| Marquez API | <http://127.0.0.1:15000/api/v1/...> | OpenLineage HTTP endpoint and REST API |
| Marquez admin | <http://127.0.0.1:15001/healthcheck> | Admin health and tasks |

The Spark 4.1 entrypoints (`spark-connect` and `spark-sts`) load the
OpenLineage Spark listener jar (`openlineage-spark_2.13-1.56.0.jar`) from
`iac/spike/jars/` and post events to `http://marquez:5000` under namespace
`data-platform`. Batch `spark-submit` jobs opt in with:

```bash
--jars /opt/jars/openlineage-spark_2.13-1.56.0.jar \
--conf spark.extraListeners=io.openlineage.spark.agent.OpenLineageSparkListener \
--conf spark.openlineage.transport.type=http \
--conf spark.openlineage.transport.url=http://marquez:5000 \
--conf spark.openlineage.namespace=data-platform
```

Fetch the jar alongside the other pinned Spark jars (see
`iac/spike/README.md`). Inspect events through the UI or API:

```bash
curl -fsS http://127.0.0.1:15000/api/v1/namespaces/data-platform/jobs
curl -fsS http://127.0.0.1:15000/api/v1/namespaces/data-platform/jobs/sts
```

`compose/verify/serving/verify-apps.sh` runs `src/alembic_platform/compute/pipelines/lineage_probe.py`, which reads
`unity.kappa.trips`, writes a small JSON summary and asserts that Marquez
stores a completed run with an output dataset. Lineage emission is
asynchronous and does not fail Spark jobs. Spark 3.5/Kyuubi, Flink and
ontology lineage import are follow-ups.

## Supabase application backend

| Endpoint | URL | Notes |
| :--- | :--- | :--- |
| API gateway / Studio | <http://127.0.0.1:54321> | Studio requires HTTP basic auth (`SUPABASE_DASHBOARD_USERNAME` / `SUPABASE_DASHBOARD_PASSWORD`) |
| Studio direct | <http://127.0.0.1:13004> | Loopback direct port |
| PostgreSQL via Supavisor (session) | `127.0.0.1:54322` | User `postgres.data-platform`, password `SUPABASE_DB_PASSWORD`, database `postgres` |
| PostgreSQL via Supavisor (transaction) | `127.0.0.1:54324` | Same credentials; transaction mode |

The gateway routes standard Supabase paths:

- `/rest/v1/*` → PostgREST (public schema)
- `/auth/v1/*` → GoTrue
- `/storage/v1/*` → Storage API + imgproxy
- `/realtime/v1/*` → Realtime websockets
- `/functions/v1/*` → Edge Runtime
- `/` → Studio (basic auth)
- `/pg/*` → postgres-meta

### BaaS web app

A separate single-page front end uses the Supabase BaaS APIs directly (Auth
signup/sign-in, PostgREST catalog mirror reads and Edge Functions) at
<http://127.0.0.1:13005>; see
[BaaS web application](supabase-frontend.md).

### Supabase Studio

Supabase Studio is the UI over Supabase and is included in the Platform
Portal: the **Jump to** section has a **Supabase Studio** card pointing at the
gateway (`http://127.0.0.1:54321`, protected by the dashboard basic-auth
credentials in `compose/.env`), and the component gallery has the
**Supabase Application Backend** tile. The direct Studio port
`http://127.0.0.1:13004` is also available for local inspection.

### Keys and credentials

All Supabase secrets are in `compose/.env`; `.env.example` contains only
placeholders. The legacy HS256 JWT keys are `SUPABASE_ANON_KEY` (client) and
`SUPABASE_SERVICE_ROLE_KEY` (server). The service-role key bypasses row-level
security and must only be used server-side. PDF/Storage transformations use
the local imgproxy service; no cloud storage is required.

### Catalog mirror

`src/alembic_platform/serving/supabase/sync_catalog.py` reads the Unity Catalog table inventory as the
read-only `svc-serving` principal and upserts it into
`public.platform_tables` through PostgREST. The table is readable by `anon`
and `authenticated`, while writes require `service_role`. Run it manually:

```bash
docker run --rm --network data-platform_default \
  -v "$PWD/apps:/app/src:ro" -v "$PWD/data/uc-tokens:/tokens:ro" -w /app \
  -e PYTHONPATH=/app/src \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog \
  -e UC_TOKEN_FILE=/tokens/serving.token \
  -e SUPABASE_URL=http://supabase-gateway:8000 \
  -e SUPABASE_SERVICE_ROLE_KEY="$(grep '^SUPABASE_SERVICE_ROLE_KEY=' compose/.env | cut -d= -f2-)" \
  data-platform/apps:latest python src/alembic_platform/serving/supabase/sync_catalog.py
```

Query it with the anon key:

```bash
curl -fsS http://127.0.0.1:54321/rest/v1/platform_tables?select=full_name,table_type \
  -H "apikey: $SUPABASE_ANON_KEY" \
  -H "Authorization: Bearer $SUPABASE_ANON_KEY"
```

The database also exposes standard Supabase schemas (`auth`, `storage`,
`realtime`, `extensions`) and the `_supabase` meta database for Supavisor.
Supabase state lives under `data/supabase/` (`db/`, `db-config/`, `storage/`,
`snippets/`, `deno-cache/`).

### Limits

- Loopback HTTP only; no TLS or external identity provider in the reference.
- Legacy HS256 JWT keys are used (no asymmetric/opaque keys).
- Edge Runtime runs with `VERIFY_JWT=false` and a minimal `hello` function;
  do not expose it beyond loopback.
- Analytics/Logflare/Vector are not enabled.
- The Supavisor connection user requires the tenant suffix
  (`pgbouncer.data-platform` or `postgres.data-platform`); a bare user gets
  `no tenant identifier provided`.
- Backup/restore chaos drills for the new Marquez and Supabase databases are
  follow-ups; state is bind-mounted and survives container restarts.
