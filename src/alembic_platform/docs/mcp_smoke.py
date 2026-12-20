#!/usr/bin/env python3
"""Minimal Streamable HTTP smoke test for the docs MCP container."""
from __future__ import annotations

import asyncio
import sys

from mcp.client import Client


async def main(url: str) -> None:
    async with Client(url, raise_exceptions=True) as client:
        tools = await client.list_tools()
        names = {tool.name for tool in tools.tools}
        required = {
            "platform_overview",
            "search_docs",
            "fetch_doc",
            "get_architecture_entity",
            "get_connection_recipe",
            "get_data_product_guide",
        }
        missing = required - names
        if missing:
            raise SystemExit(f"MCP-SMOKE-FAIL missing tools: {sorted(missing)}")

        overview = await client.call_tool("platform_overview", {})
        if overview.is_error:
            raise SystemExit(f"MCP-SMOKE-FAIL overview: {overview.content}")

        result = await client.call_tool(
            "search_docs", {"query": "connect dbcode kafka", "limit": 2}
        )
        rows = result.structured_content.get("results", [])
        if not rows or rows[0]["path"] != "connecting/dbcode.md":
            raise SystemExit(f"MCP-SMOKE-FAIL unexpected search results: {rows}")

        arch = await client.call_tool(
            "get_architecture_entity",
            {"entity_id": "SYS-DATA-PLATFORM.CNT-DOCS.CMP-MCP"},
        )
        if arch.is_error:
            raise SystemExit(f"MCP-SMOKE-FAIL architecture lookup: {arch.content}")

        cp_arch = await client.call_tool(
            "get_architecture_entity", {"entity_id": "SYS-CONTROL-PLANE"}
        )
        if cp_arch.is_error:
            raise SystemExit(f"MCP-SMOKE-FAIL control-plane lookup: {cp_arch.content}")

        print(
            "MCP-SMOKE-OK "
            f"tools={len(names)} first_result={rows[0]['path']} "
            f"docs_component={arch.structured_content['entity']['id']}"
        )


if __name__ == "__main__":
    endpoint = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8087/mcp"
    asyncio.run(main(endpoint))
