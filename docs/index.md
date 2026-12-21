# Alembic

Alembic is a model data platform built on open source projects and open
standards, documented as code with [D4](https://github.com/PaulKirwan/d4-docs).
The architecture source of truth is
[`system.arch.yaml`](https://github.com/PaulKirwan/data-platform/blob/main/system.arch.yaml);
this site is the compiled, searchable view of the repository, organized by
logical platform domain.

## Start here

| If you want to… | Start with |
| :--- | :--- |
| Start the stack, connect with DBCode and run your first queries | [Getting started](start/getting-started.md) |
| Understand the platform by logical domain | [Platform domains](domains/index.md) |
| See the architecture context, containers and component views | [Architecture](architecture/overview.md) |
| Read all service URLs, profiles and components | [Platform overview](start/platform-overview.md) |
| See every open-source product in the stack | [Open source products](start/oss-products.md) |
| Move from a governed table to a data product | [Building products](start/building-products.md) |
| Wire an agent to the documentation MCP | [Documentation MCP](domains/docs/guides/mcp.md) |
| Find local usernames/passwords and service logins | [Local reference credentials](reference/local-credentials.md) |

## Platform domains

| Domain | What it does |
| :--- | :--- |
| [Storage & Lakehouse](domains/storage/index.md) | S3-compatible Silo storage, Apache Iceberg tables and governed Parquet exports |
| [Streaming & Ingestion](domains/streaming/index.md) | Apache Kafka, Apicurio schema contracts, TLC ingestion/replay, DLQ/events and Flink streaming |
| [Compute & Query](domains/compute/index.md) | Spark 4.1/3.5, Livy, Kyuubi, Trino, pipelines, Dagster orchestration, notebooks and SQL cookbook |
| [Catalog & Governance](domains/catalog/index.md) | Unity Catalog, Dex/OIDC, KeyVault broker, OpenLineage/Marquez and policy boundaries |
| [Semantics & Analytics](domains/semantics/index.md) | Ossie semantic models, ontology, Cube Core and Metabase BI |
| [Serving & Applications](domains/serving/index.md) | Serving API, self-hosted Supabase, BaaS web app and Platform Portal |
| [Observability & Operations](domains/observability/index.md) | OpenTelemetry → Kafka → Iceberg telemetry, Prometheus, Grafana, chaos and recovery drills |
| [Agents & AI](domains/agents/index.md) | Read-only agent runtime, tool APIs, Model Gateway and documentation MCP |
| [Delivery & Deployment](domains/delivery/index.md) | Platform Deployment API, Forgejo/Woodpecker Git/CI, Git-managed and UI-managed projects, control plane |
| [Documentation & Developer Experience](domains/docs/index.md) | Documentation site, MCP knowledge surface, standards and repository layout |

## Platform architecture

- **Platform D4 views** are compiled from `system.arch.yaml` under
  [`docs/architecture/`](architecture/overview.md): L1 context, filtered L2
  container views and L3 component views.
- **Control-plane D4 architecture** is published from the sibling
  `data-platform-control-plane` repository as a checked-in snapshot under
  [Delivery → Control plane](domains/delivery/control-plane/index.md), with
  Draw.io, PlantUML, Structurizr, Mermaid and source tabs.

## Running the platform

```bash
cd compose
cp .env.example .env
docker compose --profile apps --profile compute up -d

# Optional local Git/CI testbed (loopback-only, root-equivalent Docker runner)
docker compose -f compose/docker-compose.yml --profile gitci --profile apps --profile compute --profile keyvault up -d
```

See [Platform overview](start/platform-overview.md) for service URLs, profiles
and ports, and [Getting started](start/getting-started.md) for prerequisites
and verification commands.

## How the documentation works

- **Domain pages** under `docs/domains/` group user guides, operations and
  architecture links for each logical platform domain.
- **Architecture** pages are compiled from `system.arch.yaml` by D4. Never edit
  generated diagrams or Markdown pages by hand; edit the sidecar and run the
  compiler.
- **Decisions** are append-only records in `docs/decisions.md`; planning and
  verification evidence stay under `docs/planning/` and `docs/evidence/`.
- **Control-plane publication** uses
  `scripts/docs/sync-control-plane-docs.py` with a provenance manifest and
  drift check; the site build remains self-contained from the checked-in
  snapshot.
- **Agent knowledge** is built from the same content into a read-only SQLite
  index served over MCP, including the platform domains and published
  control-plane architecture.
