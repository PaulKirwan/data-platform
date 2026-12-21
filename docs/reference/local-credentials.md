# Local reference credentials

This page lists the usernames and passwords for the **loopback-only local
reference stack**. Every value below is either the committed placeholder from
`compose/.env.example`, `data-platform-control-plane/iac/.env.example`, or a
documented local reference login from the verification evidence. **Never use
these credentials outside your local machine.**

!!! warning "Local `.env` is the source of truth"
    `compose/.env` and `data-platform-control-plane/iac/.env` are git-ignored
    and may override the placeholders below. View the active local values with
    your shell without committing them, for example:

    ```bash
    grep -E '^(UCDB_USER|UCDB_PASSWORD|LAKEHOUSE_ROOT_USER|LAKEHOUSE_ROOT_PASSWORD|SUPABASE_DASHBOARD_USERNAME|SUPABASE_DASHBOARD_PASSWORD)=' compose/.env
    grep -E '^(FORGEJO_ADMIN_USER|FORGEJO_ADMIN_PASSWORD|GIT_FORGEJO_TOKEN)=' compose/.env
    grep -E '^(GIT_FORGEJO_TOKEN|FLOWABLE_USERNAME|FLOWABLE_PASSWORD)=' ../data-platform-control-plane/iac/.env
    ```

    Generated local tokens (Forgejo provider token, Woodpecker OAuth values,
    service-principal client secrets and API keys) live only in those
    git-ignored env files or `.cache/gitci/` and are intentionally not copied
    into the documentation repository.

## End-user, admin and database logins

| System | URL / endpoint | Username | Password | Notes / source |
| :--- | :--- | :--- | :--- | :--- |
| Alembic Control Plane UI | <http://127.0.0.1:8101> | `alice@data-platform.local` | `password` | Builder; password grant uses login name `alice` |
| Alembic Control Plane UI | <http://127.0.0.1:8101> | `bob@data-platform.local` | `password` | Deployer/requester |
| Alembic Control Plane UI | <http://127.0.0.1:8101> | `carol@data-platform.local` | `password` | Approver |
| Alembic Control Plane UI | <http://127.0.0.1:8101> | `viewer@data-platform.local` | `password` | Viewer |
| Alembic Control Plane UI | <http://127.0.0.1:8101> | `admin@data-platform.local` | `password` | Platform admin |
| Forgejo | <http://forgejo.localhost:13030> | `gitci-admin` | `change-me-forgejo-admin` | `FORGEJO_ADMIN_USER` / `FORGEJO_ADMIN_PASSWORD`; service is bound on `127.0.0.1:13030` |
| Woodpecker CI | <http://127.0.0.1:13032> | `gitci-admin` | — | Sign in via **Forgejo OAuth** (redirects to `forgejo.localhost:13030`); no separate local Woodpecker password |
| Platform Portal | <http://127.0.0.1:8005> | — | — | Read-only landing/registry; no login. Control actions use a Dex bearer token |
| Documentation site | <http://127.0.0.1:8086> | — | — | Read-only; no login |
| Grafana | <http://127.0.0.1:13000> | `admin` | `change-me-grafana` | `GRAFANA_USERNAME` / `GRAFANA_PASSWORD` (`admin` / `change-me-grafana`) |
| Metabase | <http://127.0.0.1:13001> | `admin@data-platform.local` | `DataPlatform!2026` | `METABASE_USERNAME` / `METABASE_PASSWORD` |
| Cube SQL API (PostgreSQL) | `127.0.0.1:15432` | `cube` | `change-me-cube-sql` | Database `cube`; `CUBE_SQL_USER` / `CUBE_SQL_PASSWORD` |
| Portainer | <http://127.0.0.1:9002> / HTTPS `9443` | `admin` | `Portainer-12` | Local reference password; rotate if exposed beyond loopback |
| Supabase Studio | <http://127.0.0.1:54321> | `supabase` | `change-me-supabase-dashboard-password` | HTTP basic auth; `SUPABASE_DASHBOARD_USERNAME` / `SUPABASE_DASHBOARD_PASSWORD` |
| Supabase PostgreSQL | `127.0.0.1:54322` (session), `54324` (transaction) | `postgres.data-platform` | `change-me-supabase-db-password` | `SUPABASE_DB_PASSWORD`; database `postgres` |
| Kyuubi SQL gateway | `127.0.0.1:10009` | `anonymous` | *(blank)* | SASL/PLAIN; database driver **Plain** |
| Spark Thrift Server | `127.0.0.1:10000` | *(none)* | *(none)* | No authentication in the reference phase |
| JupyterLab | <http://127.0.0.1:8888> | — | token `platform` | Token login (`JUPYTER_TOKEN` default) |
| Flowable REST | `127.0.0.1:18088` | `control-plane` | `control-plane-local-placeholder` | `FLOWABLE_USERNAME` / `FLOWABLE_PASSWORD` |
| OpenBao (dev root token) | internal `openbao:8200` | — | token `change-me-openbao-dev-root-token` | Local dev root token; `OPENBAO_DEV_ROOT_TOKEN`, not a username/password login |
| Unity Catalog metastore PostgreSQL | `127.0.0.1:5432` | `uc` | `change-me-ucdb` | `UCDB_USER` / `UCDB_PASSWORD`; database `unitycatalog` |
| Silo / S3 object store | `127.0.0.1:9000`, console `9001` | `dp-foundation` | `change-me-lakehouse` | `LAKEHOUSE_ROOT_USER` / `LAKEHOUSE_ROOT_PASSWORD` |
| Control-plane PostgreSQL | `127.0.0.1:55433` | `control_plane` | `change-me-control-plane-db` | Database `control_plane` |
| Deployment API PostgreSQL | internal `deployment-db:5432` | `deployment` | `change-me-deployment-db` | Database `deployment` |
| Forgejo PostgreSQL | internal `forgejo-db:5432` | `forgejo` | `change-me-forgejo-db` | Databases `forgejo` / `woodpecker` |
| Woodpecker database | internal `forgejo-db:5432` | `woodpecker` | `change-me-woodpecker-db` | Database `woodpecker` |
| Apicurio Registry PostgreSQL | internal `registry-db:5432` | `registry` | `change-me-registry` | Database `registry` |
| Marquez PostgreSQL | internal `marquez-db:5432` | `marquez` | `change-me-marquez` | Database `marquez` |
| Metabase application PostgreSQL | internal `metabase-db:5432` | `metabase` | `change-me-metabase` | Database `metabase` |

## Service and API credentials (local placeholders)

These are not interactive logins, but are the local reference credentials used
by service clients. Keep production values in a secret manager.

| Credential | Local reference value | Notes |
| :--- | :--- | :--- |
| Dex service clients | `svc-platform`, `svc-serving`, `svc-agents` | Client secrets: `DEX_PLATFORM_CLIENT_SECRET`, `DEX_SERVING_CLIENT_SECRET`, `DEX_AGENTS_CLIENT_SECRET` (`change-me-*` placeholders) |
| Product service principals | `product-orders-*`, `product-catalog-*`, `product-analytics-*` | `*_DEPLOY` / `*_RUNTIME` client secrets are local `change-me-*` placeholders |
| Control-plane service principal | `svc-control-plane` | `DEX_CONTROL_PLANE_SERVICE_CLIENT_SECRET` / `PLATFORM_DEPLOYMENT_CLIENT_SECRET` |
| Cube API | API secret `change-me-cube-api` | `CUBE_API_SECRET`; Cube SQL login above |
| Forgejo control-plane token | value of local `GIT_FORGEJO_TOKEN` | Seeded to KeyVault broker at `secret://control-plane/git/forgejo/token`; not committed |
| Woodpecker API token | value in `.cache/gitci/woodpecker.env` | Generated by OAuth login; not committed |
| LLM gateway | token `change-me-workbench-token` | `LLM_GATEWAY_TOKEN`; external `local-ai-tools` gateway |
| Supabase API keys | placeholders in `.env.example` | `SUPABASE_ANON_KEY` (client), `SUPABASE_SERVICE_ROLE_KEY` (server) |

## Verification login commands

```bash
# Control-plane users (Dex password grant)
curl -fsS -X POST http://127.0.0.1:5556/token \
  -d 'grant_type=password&username=alice@data-platform.local&password=password&client_id=control-plane&scope=openid'

# Grafana admin
curl -fsS -u admin:change-me-grafana http://127.0.0.1:13000/api/health

# Metabase admin session
curl -fsS -X POST http://127.0.0.1:13001/api/session \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin@data-platform.local","password":"DataPlatform!2026"}'
```

If a login fails, confirm the current local value in the corresponding
git-ignored `.env` file; the committed placeholders above are not guaranteed to
match a customized local stack.
