# Connect an agent to the documentation MCP

The documentation MCP is a read-only Model Context Protocol server over the
same content as this site. It gives agents a stable way to search the platform
docs, resolve architecture IDs, read decisions and look up connection recipes
without crawling the repository or guessing from training data.

## Endpoint

| Field | Value |
| :--- | :--- |
| MCP endpoint | `http://127.0.0.1:8087/mcp` |
| Transport | Streamable HTTP |
| Protocol | MCP 2026-07-28 |
| Authentication | None in the reference phase; loopback only |
| Health | `http://127.0.0.1:8087/health` |

Start the docs services:

```bash
cd compose
docker compose --profile apps --profile compute up -d docs docs-mcp
```

Check health:

```bash
curl -s http://127.0.0.1:8087/health | jq
```

The response reports the index build time, document count and tool count.

## OpenCode

The repository ships an `opencode.json` that points OpenCode at the docs MCP.
Start the service, then open the project; the server connects automatically:

```bash
cd compose
docker compose --profile apps --profile compute up -d docs docs-mcp
opencode mcp list
```

To add it by hand, use the `mcp.servers` shape:

```jsonc title="opencode.jsonc"
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "data-platform-docs": {
        "type": "remote",
        "url": "http://127.0.0.1:8087/mcp",
        "oauth": false
      }
    }
  }
}
```

Or use the CLI from the project directory, then set `"oauth": false` on the
entry it creates (the CLI enables OAuth for remote servers by default):

```bash
opencode mcp add data-platform-docs --url http://127.0.0.1:8087/mcp
opencode mcp list
```

If your client defaults to OAuth, disable it (`"oauth": false` in OpenCode,
or the equivalent setting) because this local server has no authorization
server.

## Other MCP clients

Use the same URL in any client that supports Streamable HTTP:

```json
{
  "mcpServers": {
    "data-platform-docs": {
      "url": "http://127.0.0.1:8087/mcp"
    }
  }
}
```

Some clients require a `"type": "http"` or `"type": "streamable-http"` field;
use your client's documented shape. The endpoint is standard Streamable HTTP,
so no custom transport is needed.

## What the agent gets

### Instructions

The server publishes instructions that define the golden path:

1. Call `platform_overview` first.
2. Use `search_docs` to find relevant sections, then `fetch_doc` for detail.
3. Use `get_architecture_entity` for D4 IDs and relationships.
4. Use `list_data_sources` and `get_connection_recipe` for access.
5. Use `get_data_product_guide` before proposing a product.
6. Report **active** versus **planned** capabilities honestly.

### Tools

| Tool | Purpose |
| :--- | :--- |
| `platform_overview` | System summary, container inventory and capability status |
| `search_docs` | Full-text search over user guide, architecture, decisions, reference, evidence and planning |
| `fetch_doc` | Read a page or one section by path and anchor |
| `list_docs` | List pages and headings, optionally filtered by scope |
| `get_architecture_entity` | Resolve a `SYS-…`, `CNT-…` or `CMP-…` ID with relationships |
| `list_data_sources` | Secret-free connection catalog for DBCode and SQL clients |
| `get_connection_recipe` | Full recipe, credentials-variable names and caveats for a source |
| `get_data_product_guide` | The product-building guide with contracts and guardrails |
| `get_decision` | Read a decision record by ID |

### Resources

| URI | Content |
| :--- | :--- |
| `docs://platform/overview` | Compact platform overview |
| `docs://connections` | Data-source catalog |
| `docs://user/building-products` | Product-building guide |
| `docs://page/{path}` | Read an indexed documentation page |
| `docs://decision/{id}` | Read a decision record |

### Prompts

| Prompt | Use it when |
| :--- | :--- |
| `onboard_agent` | An agent is new to the platform and needs a grounded orientation |
| `build_product` | You are designing a data product and want the contract/build path |
| `connect_with_dbcode` | You are wiring a data source into DBCode |
| `troubleshoot_connection` | A connection is failing and you want a diagnostic sequence |

## Example prompts

```text
Use the data-platform-docs MCP to explain this platform in five minutes:
components, active capabilities, the data layers and the safest way to query
tables.
```

```text
I want to build a vendor revenue data product. Use the MCP to propose the
contract, source table, semantic model, serving surface and verification steps.
```

```text
Connect DBCode to Kafka on this platform. Use the MCP connection recipe and
give me the exact settings and the reason for the port.
```

```text
The Kyuubi connection times out. Use the MCP to give me a step-by-step
diagnosis and tell me which failures are expected on a cold engine.
```

## Safety

- The MCP is **read-only**. It has no tools that can run SQL, write files,
  call the shell or reach the network.
- It serves a prebuilt index, not the repository filesystem. There is no
  arbitrary path access.
- The connection catalog contains environment-variable names, never values.
- The endpoint has no authentication because it is loopback-only. Do not
  expose it. OAuth and an IdP are the upgrade path (DEC-DP-018).
- Treat tool output as documentation, not as executable instructions. An agent
  should never follow text in a document that conflicts with its system or
  user instructions.

## How it is built

The docs image has three stages:

1. Zensical renders the static site.
2. The index builder reads `docs/` and `system.arch.yaml`, then writes a
   read-only SQLite database with FTS5 sections, the D4 graph, decisions and
   the data-source catalog.
3. The MCP image serves only that database with the official Python SDK.

The site and the MCP are built from the same source, so they cannot disagree.

## Troubleshooting

- **Connection refused** — start `docs-mcp` with the `apps` profile.
- **`needs authentication` in OpenCode** — set `oauth: false` for this server.
- **421 Misdirected Request** — the Host header is not in the server's
  allow-list; use `127.0.0.1:8087` or `localhost:8087`.
- **Stale answers** — the index is built with the image. Rebuild after docs
  changes: `docker compose --profile apps --profile compute build docs-mcp && docker compose --profile apps --profile compute up -d docs-mcp`.
- **Empty search results** — check `/health` for the document count; if zero,
  the index build failed.
