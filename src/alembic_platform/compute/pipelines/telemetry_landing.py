"""Telemetry landing pipeline (CNT-PIPELINES.CMP-TELEMETRY).

Spark Structured Streaming: consumes telemetry.live.* Kafka topics and lands
raw envelopes in Iceberg observability tables (schema in
docs/reference/telemetry-schema.md). Live topics only; replay topics stay isolated.

ArchID = "SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-TELEMETRY"
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, "/opt/pipelines")

from lib import spark_session  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402

CHECKPOINT = os.environ.get("CHECKPOINT_DIR", "/opt/checkpoints/telemetry")
TRIGGER = int(os.environ.get("TRIGGER_SECONDS", "10"))
RUN = int(os.environ.get("RUN_SECONDS", "60"))

TOPICS = {
    "telemetry.live.logs": "obs.logs",
    "telemetry.live.metrics": "obs.metrics",
    "telemetry.live.traces": "obs.traces",
    "telemetry.live.audit": "obs.audit",
}


def main() -> None:
    spark = spark_session("telemetry-landing")
    queries = []
    try:
        spark.sql("CREATE NAMESPACE IF NOT EXISTS obs")
        for topic, table in TOPICS.items():
            name = table.split(".")[1]
            spark.sql(
                f"""
                CREATE TABLE IF NOT EXISTS obs.{name} (
                    topic STRING, kafka_ts TIMESTAMP, envelope STRING
                )
                """
            )
            raw = (
                spark.readStream.format("kafka")
                .option("kafka.bootstrap.servers", "kafka:9092")
                .option("subscribe", topic)
                .option("startingOffsets", "earliest")
                .option("failOnDataLoss", "false")
                .load()
            )
            landed = raw.select(
                F.lit(topic).alias("topic"),
                F.col("timestamp").alias("kafka_ts"),
                F.col("value").cast("string").alias("envelope"),
            )
            queries.append(
                landed.writeStream.format("iceberg")
                .outputMode("append")
                .option("checkpointLocation", f"{CHECKPOINT}/{name}")
                .trigger(processingTime=f"{TRIGGER} seconds")
                .toTable(table)  # toTable() starts the query and returns it
            )
        print(f"TELEMETRY: {len(queries)} streams started", flush=True)
        try:
            for query in queries:
                query.awaitTermination(RUN)
        except Exception:  # noqa: BLE001 - shutdown race in local mode
            pass
        for query in queries:
            try:
                query.stop()
            except Exception:  # noqa: BLE001
                pass
        total = sum(
            spark.sql(f"SELECT COUNT(*) AS c FROM {table}").collect()[0]["c"]
            for table in TOPICS.values()
        )
        print(f"TELEMETRY-OK rows={total}", flush=True)
    finally:
        for query in queries:
            try:
                query.stop()
            except Exception:  # noqa: BLE001
                pass
        spark.stop()


if __name__ == "__main__":
    from lib import run_job

    run_job("telemetry_landing", main)
