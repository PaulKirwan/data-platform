"""Lambda speed layer — Spark Structured Streaming of the lambda view
(CNT-PIPELINES.CMP-STREAM). Same source as kappa, separate `lambda` schema
(DEC-DP-010: lambda.* vs kappa.* never share tables).

ArchID = "SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-STREAM"
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, "/opt/pipelines")

from lib import spark_session  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402
from pyspark.sql.types import (  # noqa: E402
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)

CHECKPOINT = os.environ.get("CHECKPOINT_DIR", "/opt/checkpoints/lambda")
TRIGGER = int(os.environ.get("TRIGGER_SECONDS", "10"))
RUN = int(os.environ.get("RUN_SECONDS", "60"))

SCHEMA = StructType(
    [
        StructField("vendor_id", IntegerType()),
        StructField("pickup_datetime", StringType()),
        StructField("dropoff_datetime", StringType()),
        StructField("passenger_count", IntegerType()),
        StructField("trip_distance", DoubleType()),
        StructField("pickup_location_id", IntegerType()),
        StructField("dropoff_location_id", IntegerType()),
        StructField("fare_amount", DoubleType()),
        StructField("trip_key", StringType()),
    ]
)


def main() -> None:
    spark = spark_session("lambda-speed")
    try:
        spark.sql("CREATE NAMESPACE IF NOT EXISTS lambda")
        spark.sql(
            """
            CREATE TABLE IF NOT EXISTS lambda.trips (
                vendor_id INT, pickup_datetime TIMESTAMP, dropoff_datetime TIMESTAMP,
                passenger_count INT, trip_distance DOUBLE, pickup_location_id INT,
                dropoff_location_id INT, fare_amount DOUBLE, trip_key STRING
            )
            """
        )
        raw = (
            spark.readStream.format("kafka")
            .option("kafka.bootstrap.servers", "kafka:9092")
            .option("subscribe", "trips.raw")
            .option("startingOffsets", "earliest")
            .option("failOnDataLoss", "false")
            .load()
        )
        parsed = (
            raw.select(F.from_json(F.col("value").cast("string"), SCHEMA).alias("t"))
            .select("t.*")
            .withColumn("pickup_datetime", F.to_timestamp("pickup_datetime"))
            .withColumn("dropoff_datetime", F.to_timestamp("dropoff_datetime"))
        )
        query = (
            parsed.writeStream.format("iceberg")
            .outputMode("append")
            .option("checkpointLocation", CHECKPOINT)
            .trigger(processingTime=f"{TRIGGER} seconds")
            .toTable("lambda.trips")
        )
        query.awaitTermination(RUN)
        query.stop()
        count = spark.sql("SELECT COUNT(*) AS c FROM lambda.trips").collect()[0]["c"]
        print(f"LAMBDA-OK rows={count}", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    from lib import run_job

    run_job("lambda_stream", main)
