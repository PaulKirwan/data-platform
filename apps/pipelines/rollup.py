"""Telemetry rollups (CNT-PIPELINES.CMP-ROLLUP) — batch pre-aggregation so
dashboards read small tables instead of raw Iceberg scans.

ArchID = "SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-ROLLUP"
"""
from __future__ import annotations

import sys

sys.path.insert(0, "/opt/pipelines")

from lib import spark_session  # noqa: E402


def main() -> None:
    spark = spark_session("telemetry-rollups")
    try:
        spark.sql("CREATE NAMESPACE IF NOT EXISTS obs")
        spark.sql(
            """
            CREATE TABLE IF NOT EXISTS obs.rollup_logs (
                topic STRING, window_start TIMESTAMP, events BIGINT
            ) USING iceberg
            """
        )
        spark.sql("DELETE FROM obs.rollup_logs")
        spark.sql(
            """
            INSERT INTO obs.rollup_logs
            SELECT topic,
                   date_trunc('hour', kafka_ts) AS window_start,
                   COUNT(*) AS events
            FROM obs.logs
            GROUP BY topic, date_trunc('hour', kafka_ts)
            """
        )
        count = spark.sql("SELECT COUNT(*) AS c FROM obs.rollup_logs").collect()[0]["c"]
        print(f"ROLLUP-OK rows={count}", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    from lib import run_job

    run_job("rollup", main)
