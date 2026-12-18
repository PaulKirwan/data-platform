# User guide

This guide is for people who want to use the platform: connect to its data
sources, query the governed tables, understand the layers, and build data
products on top of it. It is also the human-readable source for the
[documentation MCP](agents/mcp.md), which gives agents the same grounding.

## Choose your path

| You are… | Start with | Then |
| :--- | :--- | :--- |
| New to the platform | [Getting started](getting-started.md) | [Connection matrix](connecting/index.md) |
| Connecting DBCode | [DBCode setup](connecting/dbcode.md) | [Kyuubi](connecting/kyuubi.md), [Kafka](connecting/kafka.md) |
| Querying tables | [Kyuubi SQL](connecting/kyuubi.md) | [Query cookbook](cookbook.md) |
| Building a data product | [Building products](building-products.md) | [Semantic layer](building-products.md#4-model-the-business-meaning) |
| Building a BI dashboard | [Cube and Metabase](analytics/cube-metabase.md) | [Cube SQL API](analytics/cube-metabase.md#cube-model) |
| Using lineage or Supabase | [Lineage and Supabase](operations/lineage-supabase.md) | [Architecture lineage view](../architecture/L3-lineage.md), [Supabase view](../architecture/L3-supabase.md) |
| Using the BaaS web app | [BaaS web application](operations/supabase-frontend.md) | [Supabase web app architecture view](../architecture/L3-webapp.md) |
| Wiring an agent | [Agents and MCP](agents/index.md) | [MCP client setup](agents/mcp.md) |
| Understanding the open-source stack | [Open source products](oss-products.md) | [Getting started](getting-started.md), [Versions](../versions.md) |
| Debugging a connection | [Troubleshooting](troubleshooting.md) | [Connection matrix](connecting/index.md) |

## What "active" means

The platform distinguishes **active** capabilities from **planned** ones. The
architecture pages and the documentation MCP report both. Do not assume a
capability is available because it appears in a diagram:

- **Active** — implemented and exercised by the platform verification scripts.
- **Planned** — designed and modelled, but not yet wired.

The current agent runtime resolves catalog metadata, semantic metrics,
ontology entities and serving summaries, grounds tool use in the documentation
MCP, and supports strictly read-only Spark SQL with `svc-agents` limits and
audit. Real NYC TLC dataset ingestion is active: the loader downloads pinned
TLC parquet with retry/checksum verification, normalizes it to the trip-event
contract and can replay a Bronze pickup-time window onto Kafka. See
[ingestion and Bronze replay](operations/ingestion.md).

## Safety rules

- Everything here is loopback-only in the reference phase. Do not expose the
  ports to a network.
- The Unity Catalog metastore is **metadata**. Treat it as read-only; writes
  bypass catalog invariants.
- Kyuubi and Kafka have no authentication or TLS in the reference phase. Use
  `SELECT` for exploration and do not run destructive statements.
- Never commit credentials. Read them from `compose/.env`, which is
  git-ignored; the examples here use variable names and placeholders only.
- The data domain is public NYC TLC trip data. Do not add customer data,
  secrets or personal data to the repository or documentation.
