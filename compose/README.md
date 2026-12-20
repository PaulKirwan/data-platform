# Data Platform — compose foundation

The core spine: object storage (Silo/MinIO fork), PostgreSQL, Unity Catalog
(Iceberg REST), Kafka. One command verifies the whole path including a Spark
4.1 → UC → vended-credentials → write/read round-trip.

## Quick start

```bash
cd compose
cp .env.example .env                    # local credentials, git-ignored
# fetch the Spark/Iceberg client jars first (see iac/spike/README.md):
#   iac/spike/jars/iceberg-spark-runtime-4.1_2.13-1.11.0.jar
#   iac/spike/jars/iceberg-aws-bundle-1.11.0.jar
bash compose/verify/storage/verify-foundation.sh              # up + full spine verification
```

Services and ports (loopback only): lakehouse :9000/:9001, UC :8080,
PostgreSQL :5432, Kafka :9092 + host listener :9094, UC :18080, docs :8086,
docs MCP :8087, Cube :14000 + SQL :15432, Metabase :13001, Marquez API :15000
+ admin :15001 + UI :13003, Supabase gateway :54321 + Studio :13004 +
Supavisor :54322/:54324, BaaS web app :13005, Portainer :9002/:9443.

Durable state lives in the repo-top-level `data/` tree (`lakehouse/`,
`ucdb/`, `kafka/`) per DEC-DP-009. It is git-ignored.

## Verification

`compose/verify/storage/verify-foundation.sh` asserts:

1. UC REST API live on PostgreSQL
2. Catalog metadata survives a UC restart
3. S3 write+read on the lakehouse bucket
4. Kafka produce/consume round-trip (`trips.raw`)
5. Spark 4.1 + Iceberg REST managed-table round-trip with vended credentials

Evidence: `docs/evidence/foundation-verification.md`.

## Workloads (application layer)

```bash
bash compose/verify/compute/verify-workloads.sh   # requires the foundation up + fetched jars
```

Covers: pinned real TLC download/checksum, real TLC batch + stream seed loader,
Bronze batch load, Bronze pickup-window replay onto Kafka, Kappa streaming into
Iceberg, serving API (PyIceberg over UC REST), Ossie semantic API + validator,
ontology build, monitoring agents, OTel collector -> Kafka, and the chaos
drill. Evidence: `docs/evidence/workload-verification.md` and
`docs/evidence/tlc-ingestion.md`.

```bash
bash compose/verify/serving/verify-apps.sh   # extended: UIs, event apps, agents, streaming extras
bash compose/verify/observability/verify-telemetry.sh  # OTLP producer -> collector -> Kafka
```

`telemetry-agent` runs with the `apps`/`compute` profiles. It uses the Docker
Engine API (GET only) to ship infrastructure container logs, container stats
and availability probes to the collector; see `iac/observability/otel/infra-targets.yaml`.

Extended layer (current count in `docs/evidence/apps-verification.md`): lambda
speed layer, telemetry landing/rollup/replay, reconciliation, maintenance, DLQ
quarantine, event apps, Livy/Connect/Thrift, Jupyter notebook execution,
Grafana dashboard (+13000), alert bridge, ontology graph store, agent tools,
the Model Gateway contract client, OpenLineage/Marquez lineage and the
self-hosted Supabase backend. Evidence: `docs/evidence/apps-verification.md` and
`docs/evidence/lineage-supabase.md`.

### Using the UIs

- Portal (start here): http://127.0.0.1:8005 - unified landing page with the
  system overview, links to every UI/API, the read-only configuration registry
  (`/api/config`, secrets redacted) and the Dex/RBAC-gated control plane
  (`/api/control/*`, operator token required; DEC-DP-020).
- Chaos API: http://127.0.0.1:8010 - Dex/RBAC-gated recovery drills and
  compose service actions used by the portal control plane.
- Documentation: http://127.0.0.1:8086 - the user guide, connection recipes
  (DBCode, Kyuubi, PostgreSQL, Kafka, Parquet), compiled architecture views and
  decisions. Built by Zensical; strict link validation (DEC-DP-022).
- Documentation MCP: http://127.0.0.1:8087/mcp - read-only agent knowledge
  server over the same docs (DEC-DP-024). Health at `/health`; client setup in
  `docs/domains/docs/guides/mcp.md`.
- Cube semantic API: http://127.0.0.1:14000 - BI semantic layer over the
  governed Iceberg tables through Trino; SQL API on `127.0.0.1:15432`
  (DEC-DP-025).
- Trino: http://127.0.0.1:8085 - SQL query UI and Iceberg REST catalog path
  for Cube; read-only, loopback-only.
- Dex: http://127.0.0.1:5556 - OIDC issuer for service identities; UC
  authorization is enabled (DEC-DP-018).
- Schema registry: http://127.0.0.1:18081 - Apicurio Registry 2.6.13 for the
  trip-event contract; producer validation is enforced (DEC-DP-018).
- Dagster: http://127.0.0.1:13002 - orchestration webserver for export,
  reconciliation, maintenance and ontology-rebuild jobs; state in
  `data/orch/`.
- Metabase: http://127.0.0.1:13001 - BI dashboards and questions over Cube;
  setup via `bash compose/init/analytics/setup-metabase.sh`.
- Marquez: http://127.0.0.1:13003 - OpenLineage lineage UI; API at
  http://127.0.0.1:15000; durable store `data/marquez-db/`.
- Supabase: http://127.0.0.1:54321 - self-hosted gateway (REST/Auth/Storage/
  Realtime/Functions/Studio); Studio basic auth credentials are
  `SUPABASE_DASHBOARD_USERNAME`/`SUPABASE_DASHBOARD_PASSWORD` in `.env`;
  direct Studio http://127.0.0.1:13004; state under `data/supabase/`.
- BaaS web app: http://127.0.0.1:13005 - user-facing SPA consuming Supabase
  Auth, PostgREST and Edge Functions; runtime config injected from
  `SUPABASE_URL`/`SUPABASE_ANON_KEY`; also linked from the portal.
- Portainer: http://127.0.0.1:9002 (or https://127.0.0.1:9443) - container
  management UI for the local Docker stack; the reference admin credential is
  `admin` / `Portainer-12` (12 characters, local only - change it before
  non-local use); state under `data/portainer/`.
- Grafana: http://127.0.0.1:13000 (anonymous admin; Platform folder,
  "Trips — live curated view" dashboard; core Prometheus datasource backed
  by the Metrics Store scraping the serving API `/metrics`)
- Jupyter: http://127.0.0.1:8888 (token `platform`; `notebooks/demo.ipynb`
  queries the catalog through Spark Connect)
- Silo console: http://127.0.0.1:9001

### Documentation verification

```bash
bash compose/verify/docs/verify-docs.sh
```

Builds the pinned docs images, starts `docs` + `docs-mcp`, checks the rendered
site, the raw D4 artifacts, the MCP health endpoint and a Streamable HTTP tool
call. Evidence: `docs/evidence/docs-site.md` and `docs/evidence/docs-mcp.md`.

### Cube and Metabase verification

```bash
bash compose/verify/semantics/verify-cube-metabase.sh
bash compose/init/analytics/setup-metabase-reports.sh
bash compose/init/agents/start-llm-gateway.sh
bash compose/verify/semantics/verify-metabase-ai.sh
```

`compose/verify/semantics/verify-cube-metabase.sh` starts the lakehouse, Cube, Metabase and the Metabase
application database, runs a Cube SQL query, initialises Metabase, connects it
to Cube and executes a Cube SQL question through Metabase.
`compose/init/analytics/setup-metabase-reports.sh` creates the six TLC saved questions and the **TLC
Trip Analytics** dashboard. `compose/verify/semantics/verify-metabase-ai.sh` checks the Metabase →
Workbench Model Gateway AI provider and runs a real Metabot chat turn.
Evidence: `docs/evidence/cube-metabase.md`.

### DBCode

DBCode connects from the host to the loopback listeners: Kyuubi
`127.0.0.1:10009` (Apache Hive driver), UC PostgreSQL `127.0.0.1:5432`
(read-only metadata), Kafka `127.0.0.1:9094` (host listener) and downloaded
Parquet exports. The Spark Thrift Server on `:10000` is a smoke-test endpoint,
not a catalog-configured data path. Full recipes: `docs/connecting/`.

```bash
bash compose/verify/access/verify-dbcode.sh       # Kyuubi, UC PostgreSQL, Kafka and Parquet paths
bash compose/init/storage/download-parquet.sh    # stream an export to data/lakehouse/dbcode/
```

Silo's bind-mounted objects are not directly readable Parquet, so the helper
downloads a real object through the S3 API first. Evidence:
`docs/evidence/dbcode-connectivity.md`.

### Schema registry verification

```bash
bash compose/verify/streaming/verify-registry.sh
```

Checks registry readiness, the registered `trip-event` schema, the BACKWARD
compatibility rule and producer-side validation. Evidence:
`docs/evidence/registry.md`.

### Identity provider and authorization

```bash
docker compose up -d dex uc-token-init
bash compose/init/governance/provision-uc-authz.sh
bash compose/verify/governance/verify-idp.sh
```

Dex issues client-credentials service tokens; `uc-token-init` exchanges them
for UC tokens at `data/uc-tokens/`. UC authorization is enabled, anonymous
catalog access is rejected, and the platform/serving/agent identities have
least-privilege grants. The UC signing key and config persist under
`data/uc/conf/`, so tokens survive UC restarts. Evidence:
`docs/evidence/governance.md`.

Tokens expire after 24 hours; rerun `uc-token-init` and restart clients that
cached a token at startup after expiry until a refresh sidecar lands.

### Orchestration verification

```bash
bash compose/verify/compute/verify-orchestration.sh
```

Starts Dagster and its daemon, runs the Docker-socket smoke job, the export
job and the ontology-rebuild job, and checks the daily schedule. Evidence:
`docs/evidence/orchestration.md`. Control-plane RBAC, chaos API and Portal job
launches are covered by `docs/evidence/control-plane.md` and `compose/verify/serving/verify-apps.sh`.


## Notes

- The UC container needs `uc/classpath` (PostgreSQL driver) and the
  `uc/extensions` credential generator — spike findings, see the entrypoint
  comments and `docs/evidence/dec-dp-013-stage2.md`.
- `MINIO_DOMAIN` + the `lakehouse.lakehouse` alias unify S3 addressing styles
  for the UC server's SDK.
- When the application workloads land (pipelines, serving, agents), the D4
  sidecar statuses flip `planned` → `active` with their annotations/tests.

### Start, stop and restart

`.env.example` sets `COMPOSE_PROFILES=apps,compute,keyvault`, so from this
directory `docker compose up -d`, `docker compose start` and
`docker compose restart` operate on all long-running platform containers,
including the keyvault broker/OpenBao services. Long-running services use
`restart: unless-stopped`; one-shot init containers exit 0 after seeding
buckets/topics/tokens/config. `docker compose --profile jobs up -d ingest`
runs the optional ingestion job explicitly.
