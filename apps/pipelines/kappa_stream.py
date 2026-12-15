"""Kappa pipeline — Spark Structured Streaming from Kafka into Iceberg
(CNT-PIPELINES.CMP-KAPPA, DEC-DP-010 kappa schema).

Consumes `trips.raw`, parses the trip JSON, and appends micro-batches to the
`kappa.trips` Iceberg table through Unity Catalog (vended credentials,
checkpoint on the bind-mounted data/checkpoints tree). Idempotency follows
DEC-DP-008: at-least-once delivery, deterministic trip_key retained for
consumer-side dedupe.

ArchID = "SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA"
"""
from __future__ import annotations

import os

from uc_auth import uc_token

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

CATALOG = os.environ["UC_CATALOG"]
CHECKPOINT = os.environ.get("CHECKPOINT_DIR", "/opt/checkpoints/kappa")
TRIGGER_SECONDS = int(os.environ.get("TRIGGER_SECONDS", "10"))
RUN_SECONDS = int(os.environ.get("RUN_SECONDS", "120"))

TRIP_SCHEMA = StructType(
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
    spark = (
        SparkSession.builder.appName("kappa-stream")
        .config("spark.sql.catalog.unity", "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.unity.type", "rest")
        .config(
            "spark.sql.catalog.unity.uri",
            "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
        )
        .config("spark.sql.catalog.unity.warehouse", CATALOG)
        .config("spark.sql.catalog.unity.token", uc_token())
        .config("spark.sql.catalog.unity.s3.endpoint", "http://lakehouse:9000")
        .config("spark.sql.catalog.unity.s3.path-style-access", "true")
        .config("spark.sql.catalog.unity.s3.region", "us-east-1")
        .config(
            "spark.sql.catalog.unity.credentials.uri",
            "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
        )
        .config("spark.sql.defaultCatalog", "unity")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    )
    try:
        spark.sql("CREATE NAMESPACE IF NOT EXISTS kappa")
        spark.sql(
            """
            CREATE TABLE IF NOT EXISTS kappa.trips (
                vendor_id INT,
                pickup_datetime TIMESTAMP,
                dropoff_datetime TIMESTAMP,
                passenger_count INT,
                trip_distance DOUBLE,
                pickup_location_id INT,
                dropoff_location_id INT,
                fare_amount DOUBLE,
                trip_key STRING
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
            raw.select(F.from_json(F.col("value").cast("string"), TRIP_SCHEMA).alias("t"))
            .select("t.*")
            .withColumn("pickup_datetime", F.to_timestamp("pickup_datetime"))
            .withColumn("dropoff_datetime", F.to_timestamp("dropoff_datetime"))
        )

        query = (
            parsed.writeStream.format("iceberg")
            .outputMode("append")
            .option("checkpointLocation", CHECKPOINT)
            .trigger(processingTime=f"{TRIGGER_SECONDS} seconds")
            .toTable("kappa.trips")
        )
        print("KAPPA: streaming started", flush=True)
        query.awaitTermination(RUN_SECONDS)
        query.stop()
        count = spark.sql("SELECT COUNT(*) AS c FROM kappa.trips").collect()[0]["c"]
        print(f"KAPPA-OK rows={count}", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    from lib import run_job

    run_job("kappa_stream", main)
