"""Telemetry replay engine (CNT-PIPELINES.CMP-REPLAY).

Reads an observability table window and re-emits the envelopes to isolated
replay topics, stamping every record with replay_id/is_replay (DEC-DP-008).

ArchID = "SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-REPLAY"
"""
from __future__ import annotations

import os
import sys
import uuid

sys.path.insert(0, "/opt/pipelines")

from lib import spark_session  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402

SOURCE = os.environ.get("REPLAY_SOURCE", "obs.logs")
TARGET = os.environ.get("REPLAY_TARGET", "telemetry.replay.logs")
LIMIT = int(os.environ.get("REPLAY_LIMIT", "50"))


def main() -> None:
    spark = spark_session("telemetry-replay")
    replay_id = str(uuid.uuid4())
    try:
        window = spark.sql(
            f"""
            SELECT envelope FROM {SOURCE}
            WHERE envelope IS NOT NULL
            LIMIT {LIMIT}
            """
        )
        payload = window.select(
            F.to_json(
                F.struct(
                    F.col("envelope").alias("envelope"),
                    F.lit(replay_id).alias("replay_id"),
                    F.lit(True).alias("is_replay"),
                )
            ).alias("value")
        )
        (payload.write.format("kafka")
            .option("kafka.bootstrap.servers", "kafka:9092")
            .option("topic", TARGET)
            .save())
        print(f"REPLAY-OK emitted={payload.count()} replay_id={replay_id}", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    from lib import run_job

    run_job("replay", main)
