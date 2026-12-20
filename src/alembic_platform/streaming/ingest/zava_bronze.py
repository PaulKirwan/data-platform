"""Zava PostgreSQL -> Bronze Iceberg ingestion job (CNT-INGEST.CMP-SEEDLOADER).

Published as a platform-owned ingestion job invoked by Dagster
``zava_bronze_ingestion`` and the control-plane ingestion-run trigger. Source
credentials are resolved by Dagster from a ``secret://`` reference through the
KeyVault broker and passed only as process environment; they are never printed,
logged or included in errors. Each supported base table (vector/embedding tables
are excluded) is overwritten into ``<catalog>.<schema>.<table>`` with source
table/system/ingestion timestamp/run-id metadata columns.

ArchID = "SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER"
@arch-rel: REL-INGEST-LAKEHOUSE-03
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import sys
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Mapping

ARCH_ID = "SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER"


def _emit_log(message: str, *, attrs: Mapping[str, Any] | None = None) -> None:
    try:
        try:
            from telemetry import emit_log  # type: ignore
        except ImportError:
            from alembic_platform.core.telemetry import emit_log  # type: ignore

        emit_log("ingest", ARCH_ID, message, attributes=dict(attrs or {}))
    except Exception:  # noqa: BLE001 - telemetry is fail-open
        pass


def normalize_value(value: Any) -> Any:
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return base64.b64encode(bytes(value)).decode("ascii")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (dt.datetime, dt.date, dt.time, bool, int, float, str)):
        return value
    if isinstance(value, Mapping):
        return json.dumps(value, sort_keys=True, default=str)
    if isinstance(value, (list, tuple)):
        return json.dumps(list(value), default=str)
    return str(value) if value is not None else None


def prepare_rows(
    rows: Iterable[Mapping[str, Any]],
    *,
    schema: str,
    table: str,
    ingested_at: dt.datetime,
    run_id: str,
    source_system: str,
) -> list[dict[str, Any]]:
    prepared: list[dict[str, Any]] = []
    source_table = f"{schema}.{table}"
    for row in rows:
        item = {str(key): normalize_value(value) for key, value in row.items()}
        item["_source_table"] = source_table
        item["_source_system"] = source_system
        item["_ingested_at"] = ingested_at
        item["_ingestion_run_id"] = run_id
        prepared.append(item)
    return prepared


def select_source_tables(
    tables: Iterable[str],
    columns: Mapping[str, Iterable[Any]],
) -> list[str]:
    """Select ordinary base tables, excluding vector/embedding tables."""
    selected: list[str] = []
    for table in sorted(set(str(item) for item in tables)):
        lowered = table.lower()
        if "embedding" in lowered or lowered == "raw":
            continue
        column_rows = list(columns.get(table, []))
        skip = False
        for column in column_rows:
            if isinstance(column, Mapping):
                data_type = str(column.get("data_type", "")).upper()
                udt_name = str(column.get("udt_name", "")).lower()
            elif isinstance(column, (list, tuple)) and len(column) >= 3:
                data_type = str(column[1]).upper()
                udt_name = str(column[2]).lower()
            else:
                data_type, udt_name = "", ""
            if data_type == "USER-DEFINED" or udt_name == "vector":
                skip = True
                break
        if not skip:
            selected.append(table)
    return selected


def _column_row(row: Any) -> tuple[str, str, str]:
    if isinstance(row, Mapping):
        return (
            str(row.get("column_name", "")),
            str(row.get("data_type", "")),
            str(row.get("udt_name", "")),
        )
    return (str(row[0]), str(row[1]), str(row[2]))


def discover_source_tables(conn: Any, schema: str) -> list[str]:
    table_rows = conn.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = %s AND table_type = 'BASE TABLE' "
        "ORDER BY table_name",
        (schema,),
    ).fetchall()
    tables = [
        str(row["table_name"] if isinstance(row, Mapping) else row[0])
        for row in table_rows
    ]
    columns: dict[str, list[tuple[str, str, str]]] = {}
    for table in tables:
        rows = conn.execute(
            "SELECT column_name, data_type, udt_name "
            "FROM information_schema.columns "
            "WHERE table_schema = %s AND table_name = %s "
            "ORDER BY ordinal_position",
            (schema, table),
        ).fetchall()
        columns[table] = [_column_row(row) for row in rows]
    return select_source_tables(tables, columns)


def _quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def fetch_rows(conn: Any, schema: str, table: str) -> list[dict[str, Any]]:
    with conn.cursor() as cursor:
        cursor.execute(
            f"SELECT * FROM {_quote_identifier(schema)}.{_quote_identifier(table)}"
        )
        rows = cursor.fetchall()
        names = [item.name for item in (cursor.description or [])]
    result: list[dict[str, Any]] = []
    for row in rows:
        if isinstance(row, Mapping):
            result.append(dict(row))
        else:
            result.append({name: value for name, value in zip(names, row)})
    return result


def _uc_token() -> str:
    static = os.environ.get("UC_TOKEN")
    if static:
        return static
    path = Path(os.environ.get("UC_TOKEN_FILE", "/tokens/platform.token"))
    try:
        token = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise RuntimeError(
            f"cannot read UC token file {path}; mount data/uc-tokens"
        ) from exc
    if not token:
        raise RuntimeError(f"UC token file {path} is empty")
    return token


def load_catalog():
    from pyiceberg.catalog import load_catalog

    catalog_name = os.environ.get("ZAVA_BRONZE_CATALOG", "platform")
    return load_catalog(
        catalog_name,
        **{
            "type": "rest",
            "uri": os.environ.get(
                "ICEBERG_URI",
                "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
            ),
            "warehouse": catalog_name,
            "token": _uc_token(),
            "s3.endpoint": os.environ.get("S3_ENDPOINT", "http://lakehouse:9000"),
            "s3.path-style-access": "true",
            "s3.access-key-id": os.environ.get("LAKEHOUSE_ROOT_USER", ""),
            "s3.secret-access-key": os.environ.get("LAKEHOUSE_ROOT_PASSWORD", ""),
            "s3.region": os.environ.get("AWS_REGION", "us-east-1"),
        },
    )


def write_table(catalog: Any, schema: str, table_name: str, rows: list[dict[str, Any]]) -> int:
    import pyarrow as pa

    arrow = pa.Table.from_pylist(rows)
    full_name = f"{schema}.{table_name}"
    try:
        table = catalog.load_table(full_name)
    except Exception:  # noqa: BLE001 - create on first ingestion
        catalog.create_namespace_if_not_exists(schema)
        table = catalog.create_table(full_name, schema=arrow.schema)
    table.overwrite(arrow)
    return len(rows)


def _database_settings() -> dict[str, Any]:
    password = os.environ.get("POSTGRES_PASSWORD") or os.environ.get(
        "ZAVA_POSTGRES_PASSWORD", ""
    )
    if not password:
        raise RuntimeError("source PostgreSQL password was not provided")
    return {
        "host": os.environ.get("POSTGRES_HOST", "zava-postgres"),
        "port": int(os.environ.get("POSTGRES_PORT", "5432")),
        "dbname": os.environ.get("POSTGRES_DB", "zava"),
        "user": os.environ.get("POSTGRES_USER", "postgres"),
        "password": password,
        "connect_timeout": 10,
    }


def _sanitized(text: str, password: str) -> str:
    return text.replace(password, "[REDACTED]") if password else text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tables",
        default=os.environ.get("ZAVA_INGEST_TABLES", ""),
        help="optional comma-separated source table allowlist",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    import psycopg
    from psycopg.rows import dict_row

    settings = _database_settings()
    password = str(settings["password"])
    schema = os.environ.get("POSTGRES_SCHEMA", "retail")
    output_catalog = os.environ.get("ZAVA_BRONZE_CATALOG", "platform")
    output_schema = os.environ.get("ZAVA_BRONZE_SCHEMA", "zava_bronze")
    run_id = os.environ.get("ZAVA_INGEST_RUN_ID") or f"zava-{uuid.uuid4().hex[:12]}"
    source_system = os.environ.get(
        "ZAVA_SOURCE_SYSTEM",
        f"postgresql://{settings['host']}:{settings['port']}/"
        f"{settings['dbname']}.{schema}",
    )
    allowlist = {
        item.strip()
        for item in str(args.tables or "").split(",")
        if item.strip()
    }
    ingested_at = dt.datetime.now(dt.timezone.utc)
    try:
        with psycopg.connect(row_factory=dict_row, **settings) as conn:
            tables = discover_source_tables(conn, schema)
            if allowlist:
                tables = [table for table in tables if table in allowlist]
            if not tables:
                raise RuntimeError(f"no source tables discovered in schema {schema!r}")
            if args.dry_run:
                print(
                    f"ZAVA-BRONZE-DRY-RUN schema={schema} tables={','.join(tables)}",
                    flush=True,
                )
                return 0
            catalog = load_catalog()
            total_rows = 0
            for table_name in tables:
                rows = fetch_rows(conn, schema, table_name)
                prepared = prepare_rows(
                    rows,
                    schema=schema,
                    table=table_name,
                    ingested_at=ingested_at,
                    run_id=run_id,
                    source_system=source_system,
                )
                written = write_table(
                    catalog, output_schema, table_name, prepared
                )
                total_rows += written
                print(
                    f"ZAVA-BRONZE-TABLE table={output_schema}.{table_name} "
                    f"rows={written}",
                    flush=True,
                )
            message = (
                f"ZAVA-BRONZE-OK tables={len(tables)} rows={total_rows} "
                f"schema={output_catalog}.{output_schema} run_id={run_id}"
            )
            print(message, flush=True)
            _emit_log(
                message,
                attrs={
                    "tables": len(tables),
                    "rows": total_rows,
                    "schema": f"{output_catalog}.{output_schema}",
                },
            )
            return 0
    except Exception as exc:  # noqa: BLE001 - fail closed with redacted detail
        detail = _sanitized(str(exc), password)[-500:]
        print(
            f"ZAVA-BRONZE-FAILED error={exc.__class__.__name__} detail={detail}",
            flush=True,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
