"""Controlled lambda/kappa reconciliation (CNT-PIPELINES.CMP-RECONCILE).

Compares authoritative batch (bronze) and streaming (lambda/kappa) views and
writes comparison metrics to a table the dashboard reads (DEC-DP-010).

ArchID = "SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-RECONCILE"
"""
from __future__ import annotations

import sys

sys.path.insert(0, "/opt/pipelines")

from lib import spark_session  # noqa: E402


def main() -> None:
    spark = spark_session("reconcile")
    try:
        spark.sql("CREATE NAMESPACE IF NOT EXISTS ops")
        spark.sql(
            """
            CREATE TABLE IF NOT EXISTS ops.reconciliation (
                run_ts TIMESTAMP, bronze_rows BIGINT, lambda_rows BIGINT,
                kappa_rows BIGINT, kappa_vs_bronze DOUBLE
            ) USING iceberg
            """
        )
        bronze = spark.sql("SELECT COUNT(*) AS c FROM bronze.trips").collect()[0]["c"]
        lambda_rows = spark.sql("SELECT COUNT(*) AS c FROM lambda.trips").collect()[0]["c"]
        kappa = spark.sql("SELECT COUNT(*) AS c FROM kappa.trips").collect()[0]["c"]
        ratio = round(kappa / bronze, 4) if bronze else 0.0
        spark.sql(
            f"""
            INSERT INTO ops.reconciliation
            SELECT current_timestamp(), {bronze}, {lambda_rows}, {kappa}, {ratio}
            """
        )
        print(
            f"RECONCILE-OK bronze={bronze} lambda={lambda_rows} kappa={kappa} ratio={ratio}",
            flush=True,
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
