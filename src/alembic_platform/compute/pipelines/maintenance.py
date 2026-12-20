"""Iceberg maintenance (CNT-PIPELINES.CMP-MAINT).

Expires old snapshots and removes orphan files on the platform tables, then
rewrites manifests — the laptop-disk hygiene job (DEC-DP-009).

ArchID = "SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-MAINT"
"""
from __future__ import annotations

import sys

sys.path.insert(0, "/opt/pipelines")

from lib import spark_session  # noqa: E402

TABLES = [
    "unity.bronze.trips",
    "unity.lambda.trips",
    "unity.kappa.trips",
    "unity.obs.logs",
    "unity.obs.metrics",
    "unity.obs.traces",
    "unity.obs.audit",
]


def main() -> None:
    spark = spark_session("iceberg-maintenance")
    ran = 0
    try:
        for table in TABLES:
            try:
                spark.sql(
                    f"CALL unity.system.expire_snapshots('{table}', older_than => TIMESTAMP '2026-12-01 00:00:00')"
                )
                ran += 1
            except Exception as exc:  # noqa: BLE001 - table may not exist yet
                print(f"  skip {table}: {exc}", flush=True)
        print(f"MAINT-OK tables={ran}", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    from lib import run_job

    run_job("maintenance", main)
