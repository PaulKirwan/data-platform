# Platform overview

Alembic runs as a loopback-only Docker Compose reference stack. The platform is
organized into ten logical domains; this page lists the main services, ports
and profiles you will use first.

## Domains

| Domain | Main services / surfaces |
| :--- | :--- |
| Storage & Lakehouse | Silo `:9000` (console `:9001`), Iceberg tables, Unity Catalog `:18080` |
| Streaming & Ingestion | Kafka `:9094` (host), Apicurio Registry `:18081`, ingest/replay jobs |
| Compute & Query | Spark Connect `:15002`, Spark Thrift `:10000`, Kyuubi `:10009`, Trino `:8085`, Livy `:8998`, Flink UI, JupyterLab `:8888` |
| Catalog & Governance | Unity Catalog `:18080`, Dex `:5556`, KeyVault broker `:8205`, Marquez `:13003/:15000` |
| Semantics & Analytics | Semantic API `:8000`, Cube `:14000` / SQL `:15432`, Metabase `:13001` |
| Serving & Applications | Serving API `:8002`, Supabase gateway `:54321`, BaaS web app `:13005`, Platform Portal `:8005` |
| Observability & Operations | OTLP collector host `:4318`, Prometheus `:9090`, Grafana `:13000`, chaos API `:8010` |
| Agents & AI | Agent tools/APIs, Docs MCP `:8087`, Model Gateway `:8699` (external) |
| Delivery & Deployment | Deployment API `:8206`, Forgejo `:13030`/SSH `:13031`, Woodpecker `:13032`; control plane API `:8100` / UI `:8101` (separate repo) |
| Documentation & DX | Docs site `:8086`, Docs MCP `:8087`, D4 tooling |

## Compose profiles

- `apps` — default application services, docs, Portal, deployment API and
  KeyVault broker integration.
- `compute` — Spark/Kyuubi/Trino/Livy/Flink/Jupyter compute services.
- `keyvault` — OpenBao and KeyVault broker (also included via `apps`).
- `gitci` — loopback-only Forgejo + Woodpecker server/agent; the Docker runner
  is root-equivalent and must stay local.

## Documentation and architecture

- [Platform domains](../domains/index.md)
- [Architecture overview](../architecture/overview.md)
- [Control-plane architecture](../domains/delivery/control-plane/index.md)
- [Getting started](getting-started.md)
- [Local reference credentials](../reference/local-credentials.md)
- [Portal Git & CI overview](http://127.0.0.1:8005/git)
- [Open source products](oss-products.md)
