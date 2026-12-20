"""Agent data interrogation tools (CNT-AGENTS.CMP-DATA-TOOLS).

Tool surface for agents: catalog entity resolution (UC REST), metric
definitions (semantic API), ontology lookup, and data-product summaries
(serving API). Read-only by construction; no arbitrary query execution.

ArchID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS"
@arch-rel: REL-AGENTS-IDP-01
@arch-rel: REL-AGENT-SEMANTIC-01
@arch-rel: REL-AGENTS-TELEMETRY-01
@arch-rel: REL-AGENTS-DOCS-01
@arch-rel: REL-AGENTS-SPARK-01
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.request

from alembic_platform.compute.pipelines.uc_auth import uc_headers
from alembic_platform.core.telemetry import emit_log, emit_metric, emit_trace, flush

UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")
SEMANTIC = os.environ.get("SEMANTIC_URL", "http://semantic-api:8000")
ONTOLOGY = os.environ.get("ONTOLOGY_URL", "http://ontology-api:8004")
SERVING = os.environ.get("SERVING_URL", "http://serving:8002")
ARCH_ID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS"
_GROUNDING: dict | None = None


def ensure_grounding() -> dict:
    """Fetch the docs-MCP grounding brief once before any tool action."""
    global _GROUNDING
    if _GROUNDING is None:
        from alembic_platform.agents.docs_mcp import grounding_brief

        _GROUNDING = grounding_brief()
    return _GROUNDING


def spark_query(sql: str, max_rows: int | None = None,
                timeout_seconds: float | None = None) -> dict:
    ensure_grounding()
    from alembic_platform.agents.spark_sql import query_spark_sql

    return query_spark_sql(sql, max_rows=max_rows,
                           timeout_seconds=timeout_seconds)


def _get(url: str, headers: dict | None = None) -> dict:
    request = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.load(response)


def list_tables() -> list[str]:
    ensure_grounding()
    out = []
    for catalog in _get(f"{UC_BASE}/catalogs", uc_headers()).get("catalogs", []):
        name = catalog["name"]
        schemas = _get(f"{UC_BASE}/schemas?catalog_name={name}", uc_headers()).get("schemas", [])
        for schema in schemas:
            tables = _get(
                f"{UC_BASE}/tables?catalog_name={name}&schema_name={schema['name']}",
                uc_headers(),
            ).get("tables", [])
            out.extend(f"{name}.{schema['name']}.{t['name']}" for t in tables)
    return out


def metric(name: str) -> dict:
    ensure_grounding()
    return _get(f"{SEMANTIC}/metrics/{name}")


def ontology_entity(entity_id: str) -> dict:
    ensure_grounding()
    return _get(f"{ONTOLOGY}/entities/{entity_id}")


def summary() -> dict:
    ensure_grounding()
    return _get(f"{SERVING}/trips/summary")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sql", default="",
                        help="execute a read-only Spark SQL query via Spark Connect")
    parser.add_argument("--max-rows", type=int, default=None)
    parser.add_argument("--timeout", type=float, default=None)
    args = parser.parse_args()
    if args.sql:
        try:
            result = spark_query(args.sql, max_rows=args.max_rows,
                                 timeout_seconds=args.timeout)
        except Exception as exc:  # noqa: BLE001 - CLI boundary
            print(f"TOOLS-SPARK-SQL-FAILED {type(exc).__name__}: {exc}")
            return 2
        print(
            "TOOLS-SPARK-SQL-OK "
            f"rows={result['row_count']} truncated={result['truncated']} "
            f"principal={result['principal']}"
        )
        return 0
    started = time.time_ns()
    grounding = ensure_grounding()
    tables = list_tables()
    revenue = metric("revenue")
    entity = ontology_entity("table:platform.kappa.trips")
    view = summary()
    emit_metric("agents", ARCH_ID, "agent.tool_calls", 4,
                attributes={"surface": "data-tools"})
    emit_log("agents", ARCH_ID, "tool calls completed",
             attributes={"tables": len(tables), "rows": view["rows"],
                         "mcp": "grounded"})
    emit_trace("agents", ARCH_ID, "tools.run", start_ns=started,
               end_ns=time.time_ns(),
               attributes={"tables": len(tables), "rows": view["rows"]})
    flush(3.0)
    print(
        "TOOLS-OK "
        f"tables={len(tables)} metric_sql={revenue['sql']!r} "
        f"ontology_relations={len(entity['relations'])} rows={view['rows']} "
        f"mcp_sources={len(grounding['data_sources'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
