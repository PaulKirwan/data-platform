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
                kappa_rows BIGINT, flink_rows BIGINT, kappa_vs_bronze DOUBLE,
                flink_vs_bronze DOUBLE
            ) USING iceberg
            """
        )
        # Older installs lack the flink column; add it idempotently.
        try:
            spark.sql("ALTER TABLE ops.reconciliation ADD COLUMN flink_rows BIGINT")
        except Exception:  # noqa: BLE001 - column already exists
            pass
        try:
            spark.sql("ALTER TABLE ops.reconciliation ADD COLUMN flink_vs_bronze DOUBLE")
        except Exception:  # noqa: BLE001 - column already exists
            pass

        bronze = spark.sql("SELECT COUNT(*) AS c FROM bronze.trips").collect()[0]["c"]
        lambda_rows = spark.sql("SELECT COUNT(*) AS c FROM lambda.trips").collect()[0]["c"]
        kappa = spark.sql("SELECT COUNT(*) AS c FROM kappa.trips").collect()[0]["c"]
        try:
            flink_rows = spark.sql("SELECT COUNT(*) AS c FROM kappa_flink.trips").collect()[0]["c"]
        except Exception:  # noqa: BLE001 - Flink engine not deployed yet
            flink_rows = None
        kappa_ratio = round(kappa / bronze, 4) if bronze else 0.0
        flink_ratio = f"{round(flink_rows / bronze, 4)}" if (bronze and flink_rows is not None) else "NULL"
        flink_value = flink_rows if flink_rows is not None else "NULL"
        spark.sql(
            f"""
            INSERT INTO ops.reconciliation
            SELECT current_timestamp(), {bronze}, {lambda_rows}, {kappa},
                   {flink_value}, {kappa_ratio}, {flink_ratio}
            """
        )
        print(
            f"RECONCILE-OK bronze={bronze} lambda={lambda_rows} kappa={kappa} "
            f"flink={flink_rows} kappa_ratio={kappa_ratio} flink_ratio={flink_ratio}",
            flush=True,
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    from lib import run_job

    run_job("reconcile", main)
