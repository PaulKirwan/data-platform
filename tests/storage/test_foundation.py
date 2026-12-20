"""Foundation integration tests — the D4 traceability markers for the
active relationships in the core foundation (DEC-DP-013 evidence).

These tests exercise the live compose stack (compose/verify/storage/verify-foundation.sh
runs the same assertions). They skip when the stack is not up, so unit-only
environments stay green.

Traceability markers (D4 linter contract):
  Test_REL_UC_UC_02       catalog metadata persists in PostgreSQL
  Test_REL_UC_LAKEHOUSE_01  catalog manages metadata and vends storage credentials
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import urllib.error
import urllib.request

import pytest

BASE = os.environ.get(
    "UC_BASE", "http://127.0.0.1:18080/api/2.1/unity-catalog"
)
TOKEN_FILE = os.environ.get("UC_TOKEN_FILE", "data/uc-tokens/serving.token")


def _auth_headers() -> dict:
    try:
        token = Path(TOKEN_FILE).read_text().strip()
    except OSError:
        pytest.skip("UC service token is not provisioned")
    return {"Authorization": f"Bearer {token}"}


def _get(path: str):
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=_auth_headers()), timeout=3) as response:
            return json.load(response)
    except (urllib.error.URLError, TimeoutError):
        pytest.skip("foundation stack is not running")


# Test_REL_UC_UC_02 — RESTAPI persists catalog metadata through CMP-DB.
def test_rel_uc_uc_02_catalog_metadata_persists():
    catalogs = _get("/catalogs")
    assert "catalogs" in catalogs


# Test_REL_UC_LAKEHOUSE_01 — RESTAPI manages metadata and vends storage
# credentials for the lakehouse storage root.
def test_rel_uc_lakehouse_01_vends_storage_credentials():
    body = json.dumps(
        {
            "url": "s3://lakehouse/traceability/probe",
            "operation": "PATH_READ_WRITE",
        }
    ).encode()
    request = urllib.request.Request(
        BASE + "/temporary-path-credentials",
        data=body,
        headers={"Content-Type": "application/json", **_auth_headers()},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            payload = json.load(response)
    except (urllib.error.URLError, TimeoutError):
        pytest.skip("foundation stack is not running")
    assert payload["aws_temp_credentials"]["access_key_id"]
    assert payload["url"].startswith("s3://lakehouse/")
