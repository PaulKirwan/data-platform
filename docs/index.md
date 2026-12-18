# Open Standards Data Platform

A model data platform built on open source projects and open standards, and
documented as code with [D4](https://github.com/PaulKirwan/d4-docs). The
architecture source of truth is
[`system.arch.yaml`](https://github.com/PaulKirwan/data-platform/blob/main/system.arch.yaml);
this site is a compiled, searchable view of the repository.

## Start here

| If you want to… | Start with |
| :--- | :--- |
| Start the stack, connect with DBCode and run your first queries | [User guide](user/index.md) |
| Read the system context, container and component views | [Architecture](architecture/overview.md) |
| See every open-source product in the stack by layer | [Open source products](user/oss-products.md) |
| Connect any MCP-capable agent to the read-only documentation server | [Documentation MCP](user/agents/mcp.md) |
| Move from a governed table to a data product | [Building products](user/building-products.md) |

## What runs here

| Layer | Technology | What it does |
| :--- | :--- | :--- |
| Event streaming | Apache Kafka | Carries trip events, alerts and the platform's own telemetry |
| Lakehouse | Apache Iceberg on S3-compatible storage | Bronze, lambda, kappa, observability and export tables |
| Catalog and governance | OSS Unity Catalog + PostgreSQL | Iceberg REST Catalog, namespaces, tables and vended credentials |
| Compute | Apache Spark 4.1 and 3.5 | Spark Connect, Livy job submission, JDBC access |
| SQL gateway | Apache Kyuubi | Multi-tenant HiveServer2/Thrift SQL over pooled Spark engines |
| Stream alternative | Apache Flink | The kappa comparison engine writing `kappa_flink` |
| Serving | FastAPI | Curated data products, observability queries and bi-temporal views |
| BI semantic layer | Cube Core | Versioned cubes over the governed vendor-revenue export, Postgres SQL API |
| BI application | Metabase | Dashboards and self-service questions over Cube |
| Lineage | OpenLineage + Marquez | Spark dataset/job/run lineage events, queryable API and UI |
| Application backend | Self-hosted Supabase | PostgreSQL, PostgREST, Auth, Storage, Realtime, Edge Functions, Studio, gateway |
| BaaS front end | BaaS web app (`:13005`) | Auth signup/sign-in, catalog mirror browser and Edge Function demo over Supabase BaaS APIs |
| AI | Workbench Model Gateway | OpenAI-compatible LLM seam for agents and Metabase AI |
| Semantics | Apache Ossie | Datasets, metrics, dimensions and data-product contracts |
| Observability | OpenTelemetry → Kafka → Iceberg, Prometheus, Grafana | Telemetry as governed, replayable data |
| Agents | Docs MCP + read-only tool APIs | Grounded understanding and prototype monitoring |
| Documentation | Zensical + nginx | This site, built from `docs/` on every image build |

## Running the platform

```bash
cd compose
cp .env.example .env
docker compose --profile apps --profile compute up -d
```

The docs services are part of the `apps` profile:

| Service | URL | Purpose |
| :--- | :--- | :--- |
| Platform Portal | <http://127.0.0.1:8005> | Landing page and configuration registry |
| Documentation site | <http://127.0.0.1:8086> | This site |
| Documentation MCP | <http://127.0.0.1:8087/mcp> | Agent knowledge surface |
| Cube semantic API | <http://127.0.0.1:14000> | BI semantic layer |
| Metabase | <http://127.0.0.1:13001> | BI dashboards and questions |
| Marquez lineage UI | <http://127.0.0.1:13003> | OpenLineage jobs, datasets and runs |
| Supabase API / Studio | <http://127.0.0.1:54321> | Application gateway (Studio requires basic auth; credentials in `compose/.env`) |
| BaaS web app | <http://127.0.0.1:13005> | Front end consuming Supabase Auth, PostgREST and Edge Functions |
| Grafana | <http://127.0.0.1:13000> | Dashboards |
| JupyterLab | <http://127.0.0.1:8888> | Notebook analytics |
| Kyuubi JDBC | `127.0.0.1:10009` | Governed SQL |
| Kafka (host listener) | `127.0.0.1:9094` | Topic browsing from host tools |

See the [getting-started guide](user/getting-started.md) for prerequisites and
the connection matrix.

## How the documentation works

- **Architecture** pages are compiled from `system.arch.yaml` by D4. Do not
  edit generated diagrams or Markdown pages by hand; edit the sidecar and run
  the compiler.
- **User guide** pages under `docs/user/` are hand-written and reviewed like
  code.
- **Decisions** are append-only records in `docs/decisions.md`.
- **Agent knowledge** is built from the same content into a read-only SQLite
  index and served over MCP. The site and the MCP cannot drift from each other
  because they are built from the same source tree.
