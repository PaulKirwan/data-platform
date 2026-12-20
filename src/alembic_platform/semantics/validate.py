"""Ossie model validator (CNT-SEMANTIC.CMP-VALIDATOR, CI job).

Validates each *.ossie.yaml against the essential Ossie shape and verifies
every dataset source table exists in Unity Catalog. Exit non-zero on failure.

ArchID = "SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR"
@arch-rel: REL-SEMANTIC-UC-02
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import requests
import yaml

from alembic_platform.compute.pipelines.uc_auth import uc_headers

MODELS_DIR = Path(os.environ.get("MODELS_DIR", "/models"))
UC_BASE = os.environ.get("UC_BASE", "http://unitycatalog:8080/api/2.1/unity-catalog")


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    model = yaml.safe_load(path.read_text())
    for key in ("version", "name", "datasets"):
        if key not in model:
            errors.append(f"{path.name}: missing '{key}'")
    for dataset in model.get("datasets", []):
        for key in ("name", "source"):
            if key not in dataset:
                errors.append(f"{path.name}: dataset missing '{key}'")
        for metric_def in dataset.get("metrics", []):
            if not metric_def.get("expression", {}).get("sql"):
                errors.append(
                    f"{path.name}: metric {metric_def.get('name')} has no SQL expression"
                )
        source = dataset.get("source")
        if source:
            try:
                response = requests.get(f"{UC_BASE}/tables/{source}", headers=uc_headers(), timeout=5)
                if not response.ok:
                    errors.append(f"{path.name}: bound table not in catalog: {source}")
                else:
                    print(f"  ✓ {source} exists in the catalog")
            except requests.RequestException as exc:
                errors.append(f"{path.name}: catalog unreachable: {exc}")
    return errors


def main() -> int:
    models = sorted(MODELS_DIR.glob("*.ossie.yaml"))
    if not models:
        print("no models found")
        return 1
    all_errors: list[str] = []
    for path in models:
        print(f"validating {path.name}")
        all_errors.extend(validate(path))
    if all_errors:
        for error in all_errors:
            print(f"  ✗ {error}")
        return 1
    print("VALIDATOR-OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
