# Agents & AI

The agent layer is a set of read-only tools and rule-based jobs rather than a
single autonomous service. Agents ground their answers in the read-only
documentation MCP and access governed platform data through explicit APIs.

## Guides

- [Agents and the documentation MCP](guides/index.md) — runtime capabilities,
  surfaces and start links.
- [Connect an agent to the documentation MCP](../docs/guides/mcp.md) — endpoint,
  client configuration, tools, resources and prompts.

## Safety and boundaries

- Agents run Spark SQL read-only as `svc-agents` with row/time limits and
  audit; they cannot mutate governed tables.
- Model access uses the external Workbench Model Gateway seam
  (`compose/init/agents/start-llm-gateway.sh` for the local reference).
- MCP knowledge access is read-only, loopback-only and built from the same docs
  tree as the site.

## Architecture

- [Agent Runtime](../../architecture/L3-agents.md) ·
  [Documentation Site](../../architecture/L3-docs.md)
