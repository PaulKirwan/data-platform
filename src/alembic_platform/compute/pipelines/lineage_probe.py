"""OpenLineage Spark probe job.

Reads the governed kappa table and writes a small JSON summary while the
OpenLineage Spark listener emits dataset/job/run events to Marquez. Used by
compose/verify/serving/verify-apps.sh to prove the Spark runtime -> Marquez lineage path.

ArchID = "SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME"
@arch-rel: REL-SPARK-LINEAGE-01
"""
from __future__ import annotations

import os
from pathlib import Path

from pyspark.sql import SparkSession

UC_TOKEN_FILE = os.environ.get("UC_TOKEN_FILE", "/tokens/serving.token")
OUTPUT = os.environ.get("LINEAGE_OUTPUT", "/tmp/lineage-probe-output")
TOKEN = Path(UC_TOKEN_FILE).read_text(encoding="utf-8").strip()

spark = (
    SparkSession.builder.appName("dp-tlc-lineage-probe")
    .config("spark.sql.catalog.unity", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.unity.type", "rest")
    .config(
        "spark.sql.catalog.unity.uri",
        "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
    )
    .config("spark.sql.catalog.unity.warehouse", "platform")
    .config("spark.sql.catalog.unity.token", TOKEN)
    .config("spark.sql.catalog.unity.s3.endpoint", "http://lakehouse:9000")
    .config("spark.sql.catalog.unity.s3.path-style-access", "true")
    .config(
        "spark.sql.catalog.unity.credentials.uri",
        "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
    )
    .config("spark.sql.defaultCatalog", "unity")
    .getOrCreate()
)

try:
    summary = spark.sql(
        "SELECT vendor_id, COUNT(*) AS trips "
        "FROM unity.kappa.trips GROUP BY vendor_id ORDER BY vendor_id"
    )
    summary.coalesce(1).write.mode("overwrite").json(OUTPUT)
    vendors = spark.read.json(OUTPUT).count()
    print(f"LINEAGE-PROBE-OK vendors={vendors}", flush=True)
finally:
    spark.stop()
