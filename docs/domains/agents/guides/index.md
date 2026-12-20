# Agents and the documentation MCP

Agents need two different things from the platform:

1. **Knowledge** — what the platform is, which capabilities are active, how to
   connect, which tables exist, and how to build a product.
2. **Access** — the actual data, APIs and tools, under a permission model.

The platform separates them. The [documentation MCP](../../docs/guides/mcp.md) provides
knowledge. Data access stays on Kyuubi, Spark Connect, the serving API, the
semantic API and the other documented paths.

## What the platform's agent runtime can do today

The agent runtime (`src/alembic_platform/agents/`) is a set of read-only Python tools and
rule-based scripts, not a persistent autonomous service. It can:

- authenticate as the read-only `svc-agents` Unity Catalog identity through
  Dex → UC token exchange;
- list catalog tables through the Unity Catalog REST API;
- fetch metric definitions from the semantic API;
- resolve ontology entities and relations;
- read the serving API trips summary;
- ground tool use in the documentation MCP before acting (active vs planned
  capabilities, access paths, table layers, connection recipes and the
  product-building guide) (`REL-AGENTS-DOCS-01`);
- run strictly read-only Spark SQL through Spark Connect as the `svc-agents`
  Unity Catalog principal, with per-query row/time limits and audit
  (`REL-AGENTS-SPARK-01`, DEC-DP-012);
- run rule-based monitoring checks and publish findings to Kafka;
- consume the published findings stream and score them against recorded
  incidents using telemetry evidence from UC Iceberg (`REL-AGENTS-KAFKA-02`,
  `REL-AGENTS-UC-01`);
- call the external Model Gateway for chat completions.

The runtime is still a set of tools and jobs, not a persistent autonomous
service. The read-only principal is enforced: `svc-agents` has only
catalog/schema/table `SELECT` grants, and agent Spark SQL sessions set the
catalog token to the agent identity. The documentation MCP is the shared
knowledge surface for both the platform's tools and external MCP-capable
agents.

## The two agent surfaces

| Surface | What it is | Who uses it |
| :--- | :--- | :--- |
| Documentation MCP | Read-only search and structured lookup over the user guide, architecture, decisions and connection catalog | OpenCode, Claude, Cursor, external agents, the platform's own tools |
| Platform APIs | Catalog, semantic, ontology, serving, Kafka and Spark endpoints | Applications and agents with explicit tool implementations |

## Start here

- [Connect an agent to the MCP](../../docs/guides/mcp.md) — endpoint, client configs, tools and
  example prompts.
- [Building products](../../../start/building-products.md) — the product-building guide the
  MCP exposes.
- [Architecture overview](../../../architecture/overview.md) — the systems an agent
  should understand first.
