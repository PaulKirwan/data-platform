"""Shared Spark session builder for the workload jobs (DEC-DP-017).

ArchID = "SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME"
"""
from __future__ import annotations

import os

from uc_auth import uc_token


def spark_session(app: str):
    from pyspark.sql import SparkSession

    catalog = os.environ["UC_CATALOG"]
    return (
        SparkSession.builder.appName(app)
        .config(
            "spark.sql.extensions",
            "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions",
        )
        .config("spark.sql.catalog.unity", "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.unity.type", "rest")
        .config(
            "spark.sql.catalog.unity.uri",
            "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
        )
        .config("spark.sql.catalog.unity.warehouse", catalog)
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
