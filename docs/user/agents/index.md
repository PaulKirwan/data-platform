# Agents and the documentation MCP

Agents need two different things from the platform:

1. **Knowledge** — what the platform is, which capabilities are active, how to
   connect, which tables exist, and how to build a product.
2. **Access** — the actual data, APIs and tools, under a permission model.

The platform separates them. The [documentation MCP](mcp.md) provides
knowledge. Data access stays on Kyuubi, Spark Connect, the serving API, the
semantic API and the other documented paths.

## What the platform's agent runtime can do today

The agent runtime (`apps/agents/`) is a set of read-only Python tools and
rule-based scripts, not a persistent autonomous service. It can:

- authenticate as the read-only `svc-agents` Unity Catalog identity through
  Dex → UC token exchange;
- list catalog tables through the Unity Catalog REST API;
- fetch metric definitions from the semantic API;
- resolve ontology entities and relations;
- read the serving API trips summary;
- run rule-based monitoring checks and publish findings to Kafka;
- call the external Model Gateway for chat completions.

It **cannot** yet run ad-hoc Spark SQL, enforce per-query row/time/cost
limits, or maintain a persistent tool loop. Those are planned under
DEC-DP-012. The read-only principal is now real: `svc-agents` has only
catalog/schema/table `SELECT` grants. The documentation MCP is the shared knowledge surface designed for
both the platform's tools and external MCP-capable agents; the platform's own
tools adopt it as a planned edge (`REL-AGENTS-DOCS-01`).

## The two agent surfaces

| Surface | What it is | Who uses it |
| :--- | :--- | :--- |
| Documentation MCP | Read-only search and structured lookup over the user guide, architecture, decisions and connection catalog | OpenCode, Claude, Cursor, external agents, the platform's own tools |
| Platform APIs | Catalog, semantic, ontology, serving, Kafka and Spark endpoints | Applications and agents with explicit tool implementations |

## Start here

- [Connect an agent to the MCP](mcp.md) — endpoint, client configs, tools and
  example prompts.
- [Building products](../building-products.md) — the product-building guide the
  MCP exposes.
- [Architecture overview](../../architecture/overview.md) — the systems an agent
  should understand first.
