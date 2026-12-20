"""Mirror the Unity Catalog table inventory into Supabase.

Reads catalogs/schemas/tables from the governed Unity Catalog REST API as the
read-only serving principal and upserts a compact inventory into the
``public.platform_tables`` table through the Supabase PostgREST gateway using
the service-role key. This makes the self-hosted Supabase backend a live
application-facing mirror of the platform catalog.

ArchID = "SYS-DATA-PLATFORM.CNT-SUPABASE.CMP-SYNC"
@arch-rel: REL-SUPABASE-UC-01
@arch-rel: REL-SUPABASE-REST-01
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
from typing import Any, Iterable

import requests

from alembic_platform.compute.pipelines.uc_auth import uc_headers

UC_BASE = os.environ.get(
    "UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog"
).rstrip("/")
SUPABASE_URL = os.environ.get("SUPABASE_URL", "http://supabase-gateway:8000").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
TABLE = "platform_tables"


def build_rows(
    catalogs: Iterable[dict[str, Any]],
    schemas_by_catalog: dict[str, list[dict[str, Any]]],
    tables_by_schema: dict[tuple[str, str], list[dict[str, Any]]],
    synced_at: str | None = None,
) -> list[dict[str, Any]]:
    """Flatten catalog/schema/table API responses into mirror rows."""
    stamp = synced_at or dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    rows: list[dict[str, Any]] = []
    for catalog in catalogs:
        catalog_name = str(catalog.get("name", "")).strip()
        if not catalog_name:
            continue
        for schema in schemas_by_catalog.get(catalog_name, []):
            schema_name = str(schema.get("name", "")).strip()
            if not schema_name:
                continue
            for table in tables_by_schema.get((catalog_name, schema_name), []):
                table_name = str(table.get("name", "")).strip()
                if not table_name:
                    continue
                rows.append(
                    {
                        "full_name": f"{catalog_name}.{schema_name}.{table_name}",
                        "catalog": catalog_name,
                        "schema_name": schema_name,
                        "table_name": table_name,
                        "table_type": table.get("table_type"),
                        "data_source_format": table.get("data_source_format"),
                        "storage_location": table.get("storage_location"),
                        "synced_at": stamp,
                    }
                )
    return sorted(rows, key=lambda row: row["full_name"])


def collect_catalog_rows(uc_base: str | None = None) -> list[dict[str, Any]]:
    base = (uc_base or UC_BASE).rstrip("/")
    headers = uc_headers()
    catalogs = requests.get(f"{base}/catalogs", headers=headers, timeout=10).json().get(
        "catalogs", []
    )

    def get_json(path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        response = requests.get(
            f"{base}{path}", headers=headers, params=params, timeout=10
        )
        response.raise_for_status()
        return response.json()

    schemas_by_catalog: dict[str, list[dict[str, Any]]] = {}
    tables_by_schema: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for catalog in catalogs:
        name = catalog.get("name")
        if not name:
            continue
        schemas = get_json("/schemas", {"catalog_name": name}).get("schemas", [])
        schemas_by_catalog[name] = schemas
        for schema in schemas:
            schema_name = schema.get("name")
            if not schema_name:
                continue
            tables_by_schema[(name, schema_name)] = get_json(
                "/tables", {"catalog_name": name, "schema_name": schema_name}
            ).get("tables", [])
    return build_rows(catalogs, schemas_by_catalog, tables_by_schema)


def upsert_rows(
    rows: list[dict[str, Any]],
    supabase_url: str | None = None,
    service_role_key: str | None = None,
    timeout: int = 15,
) -> list[dict[str, Any]]:
    if not rows:
        return []
    base = (supabase_url or SUPABASE_URL).rstrip("/")
    key = service_role_key or SUPABASE_SERVICE_ROLE_KEY
    if not key:
        raise RuntimeError("SUPABASE_SERVICE_ROLE_KEY is required")
    response = requests.post(
        f"{base}/rest/v1/{TABLE}?on_conflict=full_name",
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=representation",
        },
        json=rows,
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    return payload if isinstance(payload, list) else []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uc-base", default=UC_BASE)
    parser.add_argument("--supabase-url", default=SUPABASE_URL)
    args = parser.parse_args()

    rows = collect_catalog_rows(args.uc_base)
    upserted = upsert_rows(rows, supabase_url=args.supabase_url)
    print(
        f"SUPABASE-SYNC-OK tables={len(upserted)} "
        f"catalog={os.environ.get('UC_CATALOG', 'platform')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
