# Platform domains

Alembic is organized into ten logical platform domains. Each domain page links
its user guides, operator procedures and D4 architecture views.

| Domain | What it covers |
| :--- | :--- |
| [Storage & Lakehouse](storage/index.md) | S3-compatible storage, Apache Iceberg, Parquet and curated local exports |
| [Streaming & Ingestion](streaming/index.md) | Kafka, schema registry, TLC ingestion, replay, DLQ and Flink streaming |
| [Compute & Query](compute/index.md) | Spark, Livy, Kyuubi, Trino, pipelines, orchestration, notebooks and SQL cookbook |
| [Catalog & Governance](catalog/index.md) | Unity Catalog, OIDC/Dex, secrets broker, OpenLineage and policy boundaries |
| [Semantics & Analytics](semantics/index.md) | Ossie semantic models, ontology, Cube Core and Metabase BI |
| [Serving & Applications](serving/index.md) | Curated serving API, Supabase backend, BaaS web app and Platform Portal |
| [Observability & Operations](observability/index.md) | OTel → Kafka → Iceberg telemetry, Prometheus, Grafana, chaos and recovery drills |
| [Agents & AI](agents/index.md) | Read-only agent runtime, tool APIs, Model Gateway and documentation MCP |
| [Delivery & Deployment](delivery/index.md) | Platform Deployment API, Forgejo/Woodpecker Git/CI, Git-managed and UI-managed projects, control plane |
| [Documentation & Developer Experience](docs/index.md) | Documentation site, documentation MCP, standards and source layout |

## Shared start pages

- [Getting started](../start/getting-started.md)
- [Platform overview](../start/platform-overview.md)
- [Connection matrix](../connecting/index.md)
- [Open source products](../start/oss-products.md)
- [Building products](../start/building-products.md)
- [Troubleshooting](../start/troubleshooting.md)

## What "active" means

The architecture pages and documentation MCP report **active** capabilities
(implemented and exercised) separately from **planned** ones. Do not assume a
capability exists because it appears in a diagram.

## Safety rules

- Everything here is loopback-only in the reference phase. Do not expose ports
  to a network, especially the root-equivalent local Woodpecker Docker runner.
- Unity Catalog metadata is read-only through the PostgreSQL connection; direct
  writes bypass catalog invariants.
- Kyuubi and Kafka have no authentication or TLS in the reference phase. Use
  `SELECT` for exploration and never run destructive SQL.
- Never commit credentials. Use git-ignored `compose/.env`, `.cache/gitci/` and
  `iac/.env` placeholders for local integration only; examples use variable
  names and placeholders.
- Project code and manifests belong in external project repositories, never in
  the core `data-platform` or `data-platform-control-plane` repositories.
