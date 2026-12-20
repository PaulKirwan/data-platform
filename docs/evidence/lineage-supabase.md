# OpenLineage/Marquez and self-hosted Supabase

- date: 2026-12-18
- scope: `CNT-LINEAGE` (`REL-SPARK-LINEAGE-01`, `REL-LINEAGE-DB-01`,
  `REL-LINEAGE-WEB-01`, `REL-ENG-LINEAGE-01`, `REL-PORTAL-LINEAGE-01`,
  `REL-LINEAGE-TELEMETRY-01`) and `CNT-SUPABASE`
  (`REL-SUPABASE-GATEWAY-*`, `REL-SUPABASE-DB-*`, `REL-SUPABASE-UC-01`,
  `REL-SUPABASE-REST-01`, `REL-DEV-SUPABASE-01`, `REL-PORTAL-SUPABASE-01`,
  `REL-SUPABASE-TELEMETRY-01`)
- decisions: `DEC-DP-026` (OpenLineage), `DEC-DP-027` (Supabase),
  `DEC-DP-009` durable-state amendment

## OpenLineage / Marquez

`marquez-db` (PostgreSQL 16.9), `marquez` (Marquez 0.51.1, search disabled)
and `marquez-web` (0.51.1) run in the `apps` profile with bind-mounted state
under `data/marquez-db/`. Loopback ports: API `15000`, admin `15001`, UI
`13003`. Marquez config is `iac/catalog/marquez/marquez.yml`; database credentials
come from the git-ignored `compose/.env`.

The OpenLineage Spark integration jar **1.56.0**
(`openlineage-spark_2.13-1.56.0.jar`) is fetched alongside the other pinned
Spark jars. `iac/compute/spark/connect-entrypoint.sh` and
`iac/compute/spark/sts-entrypoint.sh` add the listener to the Spark 4.1 Connect and
Thrift Server startup when the jar is present, with transport type `http`,
URL `http://marquez:5000` and namespace `data-platform`. Batch jobs use the
same `spark.extraListeners` and `spark.openlineage.*` configuration.

Live verification:

- `compose/verify/serving/verify-apps.sh` runs `src/alembic_platform/compute/pipelines/lineage_probe.py` via
  `spark-submit` with the listener, Iceberg jars and OpenLineage jar. The job
  reads `unity.kappa.trips` and writes a JSON summary to
  `/tmp/lineage-probe-output`.
- Marquez API `/api/v1/namespaces/data-platform/jobs` returns the completed
  `dp_tlc_lineage_probe` job and a completed child job with an output dataset
  (`file` namespace `/tmp/lineage-probe-output`); the verification polls for
  that completed run and dataset output.
- Marquez API `/healthcheck` and Marquez Web `/healthcheck` are healthy;
  lineage metadata is stored in PostgreSQL on the bind-mounted
  `data/marquez-db/` directory.
- The Spark Thrift Server startup also registers the listener
  (`OpenLineageSparkListener`) and creates its `sts` run; Spark Connect has
  the same listener configuration.

**Limits:** lineage is emitted asynchronously (failures do not fail Spark
jobs); Kyuubi/Spark 3.5 and Flink jobs are not yet instrumented; ontology
import of Marquez lineage edges is deferred; search/OpenSearch is disabled.

## Supabase

`CNT-SUPABASE` runs the official self-hosted image set pinned in
`docs/reference/versions.md` under `compose/docker-compose.yml` (`apps` profile), with
configs vendored from `supabase/supabase@c61423c` under `iac/serving/supabase/`:

| Service | Image | Role |
| :--- | :--- | :--- |
| `supabase-db` (+ `supabase-db-init`) | `supabase/postgres:17.6.1.136` | PostgreSQL 17 with Supabase schemas/extensions; config seeded into `data/supabase/db-config/` |
| `supabase-gateway` | `envoyproxy/envoy:v1.39.6` | API gateway on `127.0.0.1:54321`, Studio root + API routes |
| `supabase-auth` | `supabase/gotrue:v2.199.0` | Email signup/password auth, JWT sessions |
| `supabase-rest` | `postgrest/postgrest:v14.18` | REST API over public schema |
| `supabase-storage` + `supabase-imgproxy` | `supabase/storage-api:v1.98.7`, `ghcr.io/imgproxy/imgproxy:v4.0.25` | File buckets and image transformations |
| `supabase-realtime` | `supabase/realtime:v2.177.1` | Change-data websockets |
| `supabase-functions` | `supabase/edge-runtime:v1.79.2` | Deno Edge Functions (`hello`) |
| `supabase-meta` + `supabase-studio` | `supabase/postgres-meta:v0.100.1`, `supabase/studio:2026.11.30-sha-2135b29` | Metadata API + Studio UI (`13004` direct) |
| `supabase-supavisor` | `supabase/supavisor:2.10.2` | Session/transaction pooler (`54322`/`54324`) |

The Envoy LDS/CDS configs use service-network aliases (`auth`, `rest`,
`meta`, `studio`, `storage`, `realtime`, `functions`, `api-gw`) and enforce
apikey checks plus Studio basic auth. All durable state is bind-mounted:
`data/supabase/db/`, `data/supabase/db-config/` (including generated pgsodium
key), `data/supabase/storage/`, `data/supabase/snippets/`; the Deno cache is
`data/supabase/deno-cache/`. Secrets and HS256 anon/service-role JWTs live in
git-ignored `compose/.env` with placeholders in `.env.example`.

`public.platform_tables` is created by
`iac/serving/supabase/volumes/db/platform.sql` and populated by
`src/alembic_platform/serving/supabase/sync_catalog.py` (`CMP-SYNC`), which reads catalogs/schemas/
tables from Unity Catalog as `svc-serving` and upserts through PostgREST with
the service-role key.

Live verification results (2026-12-18):

- Gateway `/auth/v1/health` returns GoTrue v2.199.0; Auth signup
  (`POST /auth/v1/signup`) issues an authenticated session.
- Catalog sync reports `SUPABASE-SYNC-OK tables=12`; anon
  `GET /rest/v1/platform_tables?full_name=eq.platform.kappa.trips` returns the
  mirrored governed table row.
- Studio responds `200` directly and `307`/`200` with basic auth through the
  gateway; anonymous gateway root returns `401`.
- Storage creates a bucket, uploads an object and downloads the exact body
  with the service-role key.
- Edge Function `hello` returns `{"message":"Hello from Edge Functions!"}`
  through `/functions/v1/hello`.
- Realtime tenant health reports `{"healthy":true,...}`; Supavisor accepts
  `pgbouncer.data-platform`/`postgres.data-platform` connections and returns
  `1` from `SELECT 1`.

**Limits:** loopback HTTP, legacy HS256 keys, no TLS/SSO; Edge Runtime has
`VERIFY_JWT=false` and only the minimal `hello` function; analytics/Logflare/
Vector services are not enabled; Supavisor requires a tenant-suffixed user;
backup/restore chaos drills for Marquez and Supabase databases are follow-up
work (bind-mount persistence is implemented).

## Verification

- `compose/verify/serving/verify-apps.sh` — **83 passed, 0 failed**, including the original
  79 OpenLineage/Marquez, Supabase, portal and telemetry checks plus the
  BaaS web app checks (see `docs/evidence/apps-verification.md`).
- `bash scripts/docs/build-docs.sh` — strict Zensical build passes; staging replaces
  21 Mermaid blocks (including the new `L3-lineage`, `L3-supabase` and
  previously missing `L3-trino` SVG mapping). `scripts/d4/export-architecture-svg.sh`
  reports `SVG-EXPORT-OK files=20`.
- `compose/verify/docs/verify-docs.sh` — rebuilt docs site/MCP includes the new guide, L3
  views, BaaS app pages and governance evidence: **19 passed, 0 failed**.
- Host tests: **71 passed, 109 skipped**; `tests/serving/test_lineage_supabase.py`
  covers the catalog mirror row builder, `tests/serving/test_apps.py` carries
  relationship markers and the telemetry targets test covers `lineage` and
  `supabase`.
- D4 v2 policy: `policy validate`, `assure`, `conformance` and
  `portfolio --policy` pass (`conformant`, 0 errors, 36 warnings within the
  40-warning budget); linter **0 errors, 57 warnings**; scan **0 missing /
  0 ghost** (106 active nodes, 192 relationships); see
  `docs/evidence/governance-policy.md`.
- Portal: the `Jump to` navigation includes **Supabase Studio**
  (`http://127.0.0.1:54321`, gateway basic auth) and **OpenLineage lineage UI**
  (`http://127.0.0.1:13003`), and the component gallery has one tile per
  container (28 tiles) with the Supabase, BaaS web app and OpenLineage icons
  served.
