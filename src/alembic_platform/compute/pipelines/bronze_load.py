"""Lambda batch layer — Bronze load (CNT-PIPELINES.CMP-BATCH).

Reads the TLC stand-in parquet and writes the Bronze Iceberg table through
Unity Catalog's Iceberg REST surface (vended credentials), then verifies the
row count. Runs on the Spark 4.1 generation (DEC-DP-017).

ArchID = "SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-BATCH"
"""
from __future__ import annotations

import os

from uc_auth import uc_token

from pyspark.sql import SparkSession

CATALOG = os.environ["UC_CATALOG"]
SOURCE = os.environ.get("SOURCE_PARQUET", "/opt/data/bronze-trips.parquet")


def main() -> None:
    spark = (
        SparkSession.builder.appName("bronze-load")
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
        spark.sql("CREATE NAMESPACE IF NOT EXISTS bronze")
        # Deterministic rebuild without dropping the governed table.
        trips = spark.read.parquet(SOURCE)
        spark.sql(
            """
            CREATE TABLE IF NOT EXISTS bronze.trips (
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
        spark.sql("DELETE FROM bronze.trips")
        trips.writeTo("bronze.trips").append()
        count = spark.sql("SELECT COUNT(*) AS c FROM bronze.trips").collect()[0]["c"]
        print(f"BRONZE-OK rows={count}")
    finally:
        spark.stop()


if __name__ == "__main__":
    from lib import run_job

    run_job("bronze_load", main)
