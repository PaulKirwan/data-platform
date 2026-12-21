# Getting started

## Prerequisites

- Docker Engine with Docker Compose v2
- This repository checked out locally
- DBCode installed in VS Code, Cursor, Windsurf or another compatible editor

The platform pins its versions in [the version matrix](../reference/versions.md). The
reference machine runs the whole stack on a laptop; it is not a production
deployment.

## Start the platform

```bash
cd compose
cp .env.example .env
docker compose up -d
# or bring existing containers back online:
docker compose start
docker compose restart
```

`compose/.env.example` sets `COMPOSE_PROFILES=apps,compute,keyvault` so plain
`docker compose up -d`, `docker compose start` and `docker compose restart`
include all long-running platform containers (apps, compute and the OpenBao/
keyvault broker capability). One-shot init containers (`lakehouse-init`,
`kafka-init`, `uc-token-init`, `flink-dist-init`, `supabase-db-init`) run and
exit 0; long-running services carry `restart: unless-stopped` so they come back
automatically after a Docker/host restart. The optional `jobs` service (`ingest`)
is started explicitly for batch/stream runs. To limit a shell to a subset, set
`COMPOSE_PROFILES=apps` (or `compute`) or pass `--profile` explicitly.

!!! note "Spark client jars"
    Some compute and workload paths need the pinned Spark/Iceberg client jars.
    The repository instructions in [`compose/README.md`](https://github.com/PaulKirwan/data-platform/blob/main/compose/README.md)
    describe how to fetch them.

## Open the services

| Service | URL | Notes |
| :--- | :--- | :--- |
| Platform Portal | <http://127.0.0.1:8005> | Start here for links, configuration and the Dex/RBAC control plane |
| Documentation site | <http://127.0.0.1:8086> | This guide and the architecture views |
| Documentation MCP | <http://127.0.0.1:8087/mcp> | For agents; see [MCP client setup](../domains/docs/guides/mcp.md) |
| Cube semantic API | <http://127.0.0.1:14000> | BI semantic layer; SQL API `127.0.0.1:15432` |
| Metabase | <http://127.0.0.1:13001> | BI dashboards; see [Cube and Metabase](../domains/semantics/guides/cube-metabase.md) |
| Marquez lineage UI | <http://127.0.0.1:13003> | OpenLineage lineage; see [Lineage and Supabase](../domains/serving/guides/lineage-supabase.md) |
| Supabase API / Studio | <http://127.0.0.1:54321> | Self-hosted Supabase gateway; Studio basic auth uses `SUPABASE_DASHBOARD_USERNAME`/`SUPABASE_DASHBOARD_PASSWORD` |
| BaaS web app | <http://127.0.0.1:13005> | Front end using Supabase Auth, PostgREST and Edge Functions; see [BaaS web application](../domains/serving/guides/supabase-frontend.md) |
| Platform Deployment API | <http://127.0.0.1:8206> | Environment-scoped plan/apply/rollback API; see [Deployment API](../domains/delivery/deployment-api.md) |
| KeyVault broker | <http://127.0.0.1:8205> | Resolves `secret://` references through OpenBao without exposing values |
| Forgejo (local `gitci` profile) | <http://forgejo.localhost:13030> | Local Git forge for project-repository workflows (bound on `127.0.0.1:13030`); SSH `127.0.0.1:13031` |
| Woodpecker CI (local `gitci` profile) | <http://127.0.0.1:13032> | Pipeline server/agent testbed; see [Git/CI testbed](../domains/delivery/git-ci.md) |
| Alembic Control Plane (separate repo compose) | API `127.0.0.1:8100`, UI `127.0.0.1:8101` | Governance/Git proposal/UI promotion app; see [Control plane architecture](../domains/delivery/control-plane/index.md) |
| Grafana | <http://127.0.0.1:13000> | Provisioned dashboards |
| JupyterLab | <http://127.0.0.1:8888> | Token: `platform` |
| Silo console | <http://127.0.0.1:9001> | Object-store browser |
| Unity Catalog API | <http://127.0.0.1:18080> | Iceberg REST and catalog APIs |

## Get your credentials

The local credentials live in `compose/.env`, created from
`compose/.env.example`. Never commit that file.

| Variable | Used for | Default placeholder |
| :--- | :--- | :--- |
| `UCDB_USER` | Unity Catalog PostgreSQL user | `uc` |
| `UCDB_PASSWORD` | Unity Catalog PostgreSQL password | `change-me-ucdb` |
| `LAKEHOUSE_ROOT_USER` | S3-compatible object store | `dp-foundation` |
| `LAKEHOUSE_ROOT_PASSWORD` | S3-compatible object store | `change-me-lakehouse` |
| `SUPABASE_DB_PASSWORD` | Supabase PostgreSQL / pooler | `change-me-supabase-db-password` |
| `SUPABASE_ANON_KEY` / `SUPABASE_SERVICE_ROLE_KEY` | Supabase API keys | placeholder JWTs in `.env.example` |
| `SUPABASE_DASHBOARD_USERNAME` / `SUPABASE_DASHBOARD_PASSWORD` | Supabase Studio basic auth | `supabase` / placeholder |

The placeholders in `.env.example` are **not** usable production secrets.
Change them locally if you expose the stack beyond loopback. See
[Local reference credentials](../reference/local-credentials.md) for the
complete username/password list across UIs, databases and admin consoles.

## Install DBCode

1. Install the DBCode extension from your editor's marketplace.
2. Open the DBCode panel.
3. Add a connection using the recipes in [Connecting](../connecting/index.md).

DBCode connects from the host to loopback ports. The platform's internal
service names (`kafka`, `unitycatalog`, `kyuubi`) do not resolve from the host,
so use `127.0.0.1` and the published ports.

## Verify the stack

Run these from the repository root after the stack is up:

```bash
bash compose/verify/storage/verify-foundation.sh
bash compose/verify/compute/verify-workloads.sh
bash compose/verify/serving/verify-apps.sh
bash compose/verify/docs/verify-docs.sh
# optional delivery/Git testbed
python3 scripts/delivery/gitci_e2e.py
```

`compose/verify/docs/verify-docs.sh` builds and checks the documentation site and MCP server. The
other scripts produce the evidence recorded under [Evidence](../evidence/docs-site.md).

## Try the delivery workflows

- [Platform Deployment API](../domains/delivery/deployment-api.md)
- [Local Git/CI testbed](../domains/delivery/git-ci.md)
- [Git-managed projects](../domains/delivery/git-managed-projects.md)
- [UI-managed projects](../domains/delivery/ui-managed-projects.md)

The local `gitci` profile adds Forgejo and Woodpecker. Start it explicitly with
`docker compose -f compose/docker-compose.yml --profile gitci --profile apps --profile compute --profile keyvault up -d`.
The Docker runner is root-equivalent on the host — keep it loopback-only.

## Where to go next

- [Open source products](oss-products.md) — every product in the stack, grouped from storage to presentation, and overlapping functionality.
- [Connection matrix](../connecting/index.md) — which source, driver and port.
- [Query cookbook](../domains/compute/guides/cookbook.md) — copy-paste SQL for the platform tables.
- [Building products](building-products.md) — contracts, semantics and serving.
- [Troubleshooting](troubleshooting.md) — the usual connection failures.
