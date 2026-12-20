"""Documentation MCP grounding for the agent data tools.

The agent tools consult the read-only documentation MCP before acting:
``platform_overview`` establishes active versus planned capabilities,
``search_docs`` finds access paths and table-layer guidance,
``list_data_sources`` and ``get_connection_recipe`` identify supported
connection settings, and ``get_data_product_guide`` supplies the
product-building guardrails.

ArchID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS"
@arch-rel: REL-AGENTS-DOCS-01
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
from typing import Any

MCP_URL = os.environ.get("DOCS_MCP_URL", "http://docs-mcp:8087/mcp")
_CACHE: dict[str, dict[str, Any]] = {}


def _structured(result: Any) -> dict[str, Any]:
    data = getattr(result, "structured_content", None)
    if isinstance(data, dict):
        return data
    content = getattr(result, "content", None) or []
    for item in content:
        text = getattr(item, "text", None)
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                return {"text": text}
    return {}


async def _call(client: Any, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    result = await client.call_tool(tool, arguments)
    if getattr(result, "is_error", False):
        raise RuntimeError(f"documentation MCP tool {tool} failed: {result}")
    return _structured(result)


async def _brief_async(url: str) -> dict[str, Any]:
    from mcp.client import Client

    async with Client(url, raise_exceptions=True) as client:
        overview = await _call(client, "platform_overview", {})
        access = await _call(
            client,
            "search_docs",
            {
                "query": "agent access paths governed Spark Connect Kyuubi tables",
                "scope": "user",
                "limit": 3,
            },
        )
        layers = await _call(
            client,
            "search_docs",
            {
                "query": "table layers bronze silver gold kappa lambda",
                "scope": "user",
                "limit": 3,
            },
        )
        sources = await _call(client, "list_data_sources", {})
        recipe = await _call(client, "get_connection_recipe", {"source": "kyuubi"})
        recipe_source = recipe.get("source", recipe)
        guide = await _call(client, "get_data_product_guide", {})
    guide_content = guide.get("content", "")
    if not isinstance(guide_content, str):
        guide_content = json.dumps(guide_content)
    return {
        "url": url,
        "overview": {
            "system": overview.get("system"),
            "status_counts": overview.get("status_counts"),
            "index": overview.get("index"),
            "notes": overview.get("notes"),
        },
        "access_paths": access.get("results", []),
        "table_layers": layers.get("results", []),
        "data_sources": [
            {
                "id": item.get("id"),
                "status": item.get("status"),
                "tier": item.get("tier"),
                "summary": item.get("summary"),
            }
            for item in sources.get("sources", [])
        ],
        "connection_recipe": {
            "id": recipe_source.get("id"),
            "driver": recipe_source.get("driver"),
            "endpoint": recipe_source.get("endpoint"),
            "auth": recipe_source.get("auth"),
            "caveats": recipe_source.get("caveats", []),
        },
        "product_guide": {
            "keys": sorted(guide.keys()),
            "excerpt": guide_content[:600],
        },
    }


def grounding_brief(url: str | None = None, refresh: bool = False) -> dict[str, Any]:
    """Fetch and cache the docs-MCP grounding brief for agent tool use."""
    endpoint = url or os.environ.get("DOCS_MCP_URL", MCP_URL)
    if refresh or endpoint not in _CACHE:
        _CACHE[endpoint] = asyncio.run(_brief_async(endpoint))
    return _CACHE[endpoint]


async def _tool_async(url: str, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    from mcp.client import Client

    async with Client(url, raise_exceptions=True) as client:
        return await _call(client, tool, arguments)


def mcp_call(tool: str, arguments: dict[str, Any] | None = None,
             url: str | None = None) -> dict[str, Any]:
    return asyncio.run(
        _tool_async(url or os.environ.get("DOCS_MCP_URL", MCP_URL), tool,
                    arguments or {})
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brief", action="store_true",
                        help="print the grounding brief summary")
    parser.add_argument("--tool", default="platform_overview")
    parser.add_argument("--args", default="{}",
                        help="JSON arguments for --tool")
    args = parser.parse_args()
    if args.brief:
        brief = grounding_brief(refresh=True)
        overview = brief["overview"]
        print(
            "DOCS-MCP-OK "
            f"statuses={overview.get('status_counts')} "
            f"sources={len(brief['data_sources'])} "
            f"access_paths={len(brief['access_paths'])} "
            f"layers={len(brief['table_layers'])} "
            f"recipe={brief['connection_recipe'].get('id')} "
            f"guide_keys={len(brief['product_guide']['keys'])}"
        )
        return 0
    result = mcp_call(args.tool, json.loads(args.args))
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
