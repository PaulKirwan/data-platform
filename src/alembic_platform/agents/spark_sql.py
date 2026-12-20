"""Read-only Spark SQL interrogation tool for agents.

Executes a strictly validated read-only statement over Spark Connect with the
``svc-agents`` Unity Catalog token set as the session catalog token, so UC
enforces the read-only principal on every query.  Per-query row and wall-clock
limits are enforced client-side, and every query emits an audit record onto the
telemetry stream (DEC-DP-012).

ArchID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS"
@arch-rel: REL-AGENTS-SPARK-01
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import time
from typing import Any

from alembic_platform.compute.pipelines.uc_auth import get_uc_token
from alembic_platform.core.telemetry import emit_audit, emit_log, emit_metric, emit_trace, flush

ARCH_ID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-DATA-TOOLS"
SPARK_URL = os.environ.get("SPARK_CONNECT_URL", "sc://spark-connect:15002")
DEFAULT_MAX_ROWS = int(os.environ.get("SPARK_SQL_MAX_ROWS", "100"))
DEFAULT_TIMEOUT = float(os.environ.get("SPARK_SQL_TIMEOUT_SECONDS", "30"))
AGENT_TOKEN_FILE = os.environ.get("AGENT_UC_TOKEN_FILE", "/tokens/agents.token")

_READ_ONLY_START = ("SELECT", "WITH", "SHOW", "DESCRIBE", "DESC", "EXPLAIN")
_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|CREATE|DROP|ALTER|TRUNCATE|GRANT|REVOKE|"
    r"REPLACE|COPY|LOAD|CALL|SET|RESET|CACHE|UNCACHE|REFRESH|ANALYZE|MSCK|"
    r"EXPORT|IMPORT|VACUUM|OPTIMIZE)\b",
    re.IGNORECASE,
)


def _strip_literals_and_comments(sql: str) -> str:
    cleaned = re.sub(r"--[^\n]*", " ", sql)
    cleaned = re.sub(r"/\*.*?\*/", " ", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"'(?:''|[^'])*'", "''", cleaned)
    cleaned = re.sub(r'"(?:""|[^"])*"', '""', cleaned)
    return cleaned


def validate_read_only_sql(sql: str) -> str:
    """Validate the statement is a single read-only query; return it stripped."""
    statement = (sql or "").strip()
    if not statement:
        raise ValueError("SQL statement is empty")
    if statement.endswith(";"):
        statement = statement[:-1].rstrip()
    if ";" in statement:
        raise ValueError("multiple SQL statements are not allowed")
    cleaned = _strip_literals_and_comments(statement).lstrip()
    first = cleaned.split(None, 1)[0].upper() if cleaned.split() else ""
    if first not in _READ_ONLY_START:
        raise ValueError(
            f"only read-only statements are allowed ({', '.join(_READ_ONLY_START)}); "
            f"got {first or 'empty'}"
        )
    if first == "WITH":
        # A CTE may hide a write in its main statement; our forbidden-keyword
        # check below catches INSERT/UPDATE/DELETE/etc.
        pass
    match = _FORBIDDEN.search(cleaned)
    if match:
        raise ValueError(f"statement contains forbidden keyword: {match.group(1)}")
    return statement


def read_agent_token(path: str | None = None) -> str:
    token_path = path or AGENT_TOKEN_FILE
    token = get_uc_token(token_file=token_path)
    if not token:
        raise RuntimeError(f"no UC token available at {token_path}")
    return token


def _jsonable(rows: list[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        try:
            value = row.asDict(recursive=True)
        except Exception:  # noqa: BLE001 - Row-like fallback
            value = dict(row)
        out.append(json.loads(json.dumps(value, default=str)))
    return out


def query_spark_sql(
    sql: str,
    *,
    max_rows: int | None = None,
    timeout_seconds: float | None = None,
    spark_url: str | None = None,
    token_path: str | None = None,
) -> dict[str, Any]:
    """Execute a validated read-only SQL query with limits and audit."""
    started = time.time_ns()
    limit = max(1, int(max_rows or DEFAULT_MAX_ROWS))
    timeout = max(0.5, float(timeout_seconds or DEFAULT_TIMEOUT))
    url = spark_url or os.environ.get("SPARK_CONNECT_URL", SPARK_URL)
    sql_hash = hashlib.sha256((sql or "").encode()).hexdigest()[:16]
    status = "error"
    rows: list[dict[str, Any]] = []
    truncated = False
    try:
        statement = validate_read_only_sql(sql)
        token = read_agent_token(token_path)
        from pyspark.sql import SparkSession

        spark = SparkSession.builder.remote(url).getOrCreate()
        try:
            spark.conf.set("spark.sql.catalog.unity.token", token)
            first = statement.lstrip().split(None, 1)[0].upper()
            execute_sql = statement
            if first in ("SELECT", "WITH"):
                execute_sql = (
                    f"SELECT * FROM ({statement}) AS agent_query LIMIT {limit}"
                )
            frame = spark.sql(execute_sql)
            try:
                frame = frame.limit(limit)
            except Exception:  # noqa: BLE001 - command frames may not support limit
                pass
            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            future = executor.submit(frame.collect)
            try:
                result_rows = future.result(timeout=timeout)
            except concurrent.futures.TimeoutError as exc:
                interrupt = getattr(spark, "interruptAll", None)
                if callable(interrupt):
                    try:
                        interrupt()
                    except Exception:  # noqa: BLE001
                        pass
                raise TimeoutError(
                    f"Spark SQL exceeded {timeout:.1f}s deadline"
                ) from exc
            finally:
                executor.shutdown(wait=False)
            rows = _jsonable(result_rows)
            truncated = len(rows) >= limit
            status = "ok"
        finally:
            try:
                spark.stop()
            except Exception:  # noqa: BLE001
                pass
    except Exception as exc:
        duration_ms = (time.time_ns() - started) / 1_000_000
        emit_audit(
            "agents", ARCH_ID, "spark.sql.query",
            attributes={
                "principal": "svc-agents",
                "status": "error",
                "error": type(exc).__name__,
                "sql_sha256": sql_hash,
                "max_rows": limit,
                "timeout_seconds": timeout,
                "duration_ms": round(duration_ms, 3),
            },
        )
        emit_log("agents", ARCH_ID, f"spark sql failed: {type(exc).__name__}",
                 severity="ERROR",
                 attributes={"principal": "svc-agents", "sql_sha256": sql_hash})
        emit_metric("agents", ARCH_ID, "agent.spark_sql.failed", 1,
                    attributes={"principal": "svc-agents"})
        flush(3.0)
        raise
    duration_ms = (time.time_ns() - started) / 1_000_000
    emit_audit(
        "agents", ARCH_ID, "spark.sql.query",
        attributes={
            "principal": "svc-agents",
            "status": "ok",
            "rows": len(rows),
            "truncated": truncated,
            "sql_sha256": sql_hash,
            "max_rows": limit,
            "timeout_seconds": timeout,
            "duration_ms": round(duration_ms, 3),
        },
    )
    emit_log("agents", ARCH_ID, "spark sql completed",
             attributes={"principal": "svc-agents", "rows": len(rows),
                         "truncated": truncated})
    emit_metric("agents", ARCH_ID, "agent.spark_sql.duration", duration_ms,
                unit="ms", attributes={"principal": "svc-agents"})
    emit_metric("agents", ARCH_ID, "agent.spark_sql.rows", len(rows),
                attributes={"principal": "svc-agents"})
    emit_trace("agents", ARCH_ID, "spark.sql", start_ns=started,
               end_ns=time.time_ns(),
               attributes={"principal": "svc-agents", "rows": len(rows),
                           "status": "ok"})
    flush(3.0)
    return {
        "sql": statement,
        "principal": "svc-agents",
        "rows": rows,
        "row_count": len(rows),
        "max_rows": limit,
        "truncated": truncated,
        "duration_ms": round(duration_ms, 3),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sql", required=True)
    parser.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    # Agent tools ground tool use in the docs MCP before acting.
    from alembic_platform.agents.docs_mcp import grounding_brief

    grounding_brief()
    try:
        result = query_spark_sql(
            args.sql, max_rows=args.max_rows, timeout_seconds=args.timeout
        )
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        print(f"SPARK-SQL-FAILED {type(exc).__name__}: {exc}")
        return 2
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
    print(
        f"SPARK-SQL-OK rows={result['row_count']} "
        f"truncated={result['truncated']} principal={result['principal']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
