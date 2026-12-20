"""Documentation index and MCP server tests.

These tests build a real index from the repository docs and exercise the MCP
tool surface in memory. They do not need the compose stack.

Traceability: the docs MCP components and relationships are planned until the
compose verification lands; annotations are added in the implementation files.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from mcp.client import Client

from alembic_platform.docs import build_index, mcp_server

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def index_path(tmp_path):
    out = tmp_path / "docs.db"
    summary = build_index.build(
        docs_dir=ROOT / "docs",
        arch_path=ROOT / "system.arch.yaml",
        sources_path=ROOT / "docs/connecting/sources.yaml",
        out_path=out,
    )
    assert summary["documents"] > 20
    assert summary["sections"] > 100
    assert summary["source_count"] == 6
    return out


def _call(coro):
    return asyncio.run(coro)


# Test_REL_ENG_DOCS_01 — the docs site serves the user guide (compose/verify/docs/verify-docs.sh)
# Test_REL_ANALYST_DOCS_01 — the docs site serves connection and SQL guides (compose/verify/docs/verify-docs.sh)
# Test_REL_DEV_DOCS_01 — the docs site serves API and platform guides (compose/verify/docs/verify-docs.sh)
# Test_REL_PORTAL_DOCS_01 — the portal links to the docs site (compose/verify/serving/verify-apps.sh)
# @arch-rel: REL-AGENT-DOCS-01


def test_prepare_docs_site_builds_multi_format_tabs(tmp_path):
    import subprocess
    import sys

    out = tmp_path / "docs-site"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "docs" / "prepare-docs-site.py"),
         "--source", str(ROOT), "--out", str(out)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "svg_blocks=30 format_tabs=6" in result.stdout
    tabs = sorted((out / "docs" / "architecture").glob("*.md"))
    tabbed = [
        path for path in tabs
        if '=== "Rendered (SVG)"' in path.read_text(encoding="utf-8")
    ]
    assert len(tabbed) == 22

    page = (out / "docs" / "architecture" / "L3-docs.md").read_text(
        encoding="utf-8"
    )
    for needle in (
        '=== "Rendered (SVG)"',
        '=== "PlantUML render"',
        '=== "Structurizr render"',
        '=== "Mermaid"',
        '=== "PlantUML source"',
        '=== "Structurizr DSL"',
        "/architecture/L3-docs.puml.svg",
        "/architecture/structurizr-L3-docs.svg",
        "/architecture/structurizr-L3-docs-key.svg",
        "/architecture/L3-docs.puml",
        "/architecture/L3-docs.dsl",
        "@enduml",
    ):
        assert needle in page

    l2 = (out / "docs" / "architecture" / "L2-data.md").read_text(
        encoding="utf-8"
    )
    for needle in (
        "/architecture/L2-data.puml.svg",
        "/architecture/structurizr-L2-data.svg",
        "/architecture/L2-data.puml",
        "/architecture/L2-data.dsl",
    ):
        assert needle in l2

    cp = (out / "docs" / "domains" / "delivery" / "control-plane"
          / "architecture" / "L3-api.md").read_text(encoding="utf-8")
    for needle in (
        '=== "Rendered (SVG)"',
        "/domains/delivery/control-plane/architecture/L3-api.svg",
        "/domains/delivery/control-plane/architecture/L3-api.puml.svg",
        "/domains/delivery/control-plane/architecture/structurizr-L3-api.svg",
        "/domains/delivery/control-plane/architecture/L3-api.dsl",
    ):
        assert needle in cp


def test_mcp_tool_surface(index_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "DB_PATH", index_path)

    async def scenario():
        async with Client(mcp_server.mcp, raise_exceptions=True) as connection:
            tools = await connection.list_tools()
            names = {tool.name for tool in tools.tools}
            assert {
                "platform_overview",
                "search_docs",
                "fetch_doc",
                "list_docs",
                "get_architecture_entity",
                "list_data_sources",
                "get_connection_recipe",
                "get_data_product_guide",
                "get_decision",
            } <= names
            overview = (await connection.call_tool("platform_overview", {})).structured_content
            assert overview["system"]["id"] == "SYS-DATA-PLATFORM"
            assert overview["counts"]["container"] >= 20
            assert overview["recent_decisions"]

    _call(scenario())


def test_search_prefers_user_guide_over_tickets(index_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "DB_PATH", index_path)

    async def scenario():
        async with Client(mcp_server.mcp, raise_exceptions=True) as connection:
            result = await connection.call_tool(
                "search_docs", {"query": "connect with dbcode", "limit": 5}
            )
            rows = result.structured_content["results"]
            assert rows
            assert rows[0]["path"] == "connecting/dbcode.md"
            assert all(row["scope"] != "planning" for row in rows)

    _call(scenario())


def test_fetch_doc_and_connection_recipe(index_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "DB_PATH", index_path)

    async def scenario():
        async with Client(mcp_server.mcp, raise_exceptions=True) as connection:
            doc = await connection.call_tool(
                "fetch_doc", {"path": "domains/streaming/guides/kafka.md", "section": "Connect"}
            )
            assert "127.0.0.1:9094" in doc.structured_content["content"]

            recipe = await connection.call_tool(
                "get_connection_recipe", {"source": "uc-postgres"}
            )
            source = recipe.structured_content["source"]
            assert source["credentials_env"] == ["UCDB_USER", "UCDB_PASSWORD"]
            assert "UCDB_PASSWORD" in json.dumps(source)
            assert "change-me-ucdb" not in json.dumps(source)

    _call(scenario())


def test_path_traversal_is_rejected(index_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "DB_PATH", index_path)

    async def scenario():
        async with Client(mcp_server.mcp, raise_exceptions=True) as connection:
            result = await connection.call_tool(
                "fetch_doc", {"path": "../system.arch.yaml"}
            )
            assert result.is_error

    _call(scenario())


def test_architecture_entity_and_decision(index_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "DB_PATH", index_path)

    async def scenario():
        async with Client(mcp_server.mcp, raise_exceptions=True) as connection:
            entity = await connection.call_tool(
                "get_architecture_entity", {"entity_id": "SYS-DATA-PLATFORM.CNT-DOCS"}
            )
            component_ids = {
                component["id"] for component in entity.structured_content["components"]
            }
            assert "SYS-DATA-PLATFORM.CNT-DOCS.CMP-MCP" in component_ids

            decision = await connection.call_tool(
                "get_decision", {"decision_id": "DEC-DP-024"}
            )
            assert "Documentation MCP" in decision.structured_content["title"]

            cp_entity = await connection.call_tool(
                "get_architecture_entity", {"entity_id": "SYS-CONTROL-PLANE"}
            )
            assert cp_entity.structured_content["entity"]["id"] == "SYS-CONTROL-PLANE"
            cp_decision = await connection.call_tool(
                "get_decision", {"decision_id": "DEC-CP-026"}
            )
            assert "promotion" in cp_decision.structured_content["title"].lower()

    _call(scenario())


def test_resources_and_prompts(index_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "DB_PATH", index_path)

    async def scenario():
        async with Client(mcp_server.mcp, raise_exceptions=True) as connection:
            resources = await connection.list_resources()
            uris = {resource.uri for resource in resources.resources}
            assert "docs://platform/overview" in uris
            assert "docs://connections" in uris

            page = await connection.read_resource("docs://page/domains/compute/guides/kyuubi.md")
            assert "Kyuubi" in page.contents[0].text

            prompts = await connection.list_prompts()
            names = {prompt.name for prompt in prompts.prompts}
            assert {"onboard_agent", "build_product", "connect_with_dbcode"} <= names

    _call(scenario())
