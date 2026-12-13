# Spike stage 2 — Spark 3.5 + Iceberg REST against Unity Catalog OSS.
# Verifies DEC-DP-013 checklist item 2 via the open-standard path: the
# Iceberg REST Catalog protocol (UC 0.7's /iceberg surface), not the UC
# Spark connector (which exists only for Spark 4.x).
import os
import time
from pathlib import Path
import sys

from pyspark.sql import SparkSession

UC_CATALOG = os.environ["UC_CATALOG"]


def fail(msg: str) -> None:
    print(f"STAGE2-FAIL: {msg}", flush=True)
    sys.exit(1)


spark = (
    SparkSession.builder.appName("stage2-iceberg-rest")
    .config("spark.sql.catalog.unity", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.unity.type", "rest")
    .config(
        "spark.sql.catalog.unity.uri",
        "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
    )
    .config("spark.sql.catalog.unity.warehouse", UC_CATALOG)
    .config("spark.sql.catalog.unity.token", Path(os.environ.get("UC_TOKEN_FILE", "/tokens/platform.token")).read_text().strip())
    # S3 object store (Silo) with path-style addressing
    .config("spark.sql.catalog.unity.s3.endpoint", "http://lakehouse:9000")
    .config("spark.sql.catalog.unity.s3.path-style-access", "true")
    .config("spark.sql.catalog.unity.s3.region", "us-east-1")
    # Base URI the client uses to resolve relative vended-credential refresh
    # endpoints ("credentials.uri"); without it the refresh GET has no host.
    .config(
        "spark.sql.catalog.unity.credentials.uri",
        "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
    )
    .config("spark.sql.defaultCatalog", "unity")
    .config("spark.sql.shuffle.partitions", "2")
    .getOrCreate()
)

try:
    print("STAGE2: session up; namespaces:", flush=True)
    spark.sql("SHOW NAMESPACES").show()

    spark.sql("CREATE NAMESPACE IF NOT EXISTS stage2")
    print("STAGE2: namespace stage2 ready", flush=True)

    table = f"stage2.trips_{int(time.time())}"
    spark.sql(
        f"""
        CREATE TABLE {table} (
            vendor_id INT NOT NULL,
            pickup_ts TIMESTAMP NOT NULL,
            fare_amount DOUBLE
        )
        """
    )
    print("STAGE2: table created", flush=True)

    spark.sql(
        f"""
        INSERT INTO {table}
        VALUES (1, TIMESTAMP '2024-05-01 08:30:00', 12.5),
               (2, TIMESTAMP '2024-05-01 09:15:00', 23.75),
               (1, TIMESTAMP '2024-05-02 18:45:00', 8.0)
        """
    )
    count = spark.sql(f"SELECT COUNT(*) AS c FROM {table}").collect()[0]["c"]
    print(f"STAGE2: rows after insert: {count}", flush=True)
    if count != 3:
        fail(f"expected 3 rows, got {count}")

    spark.sql(f"DELETE FROM {table} WHERE fare_amount > 20.0")
    count = spark.sql(f"SELECT COUNT(*) AS c FROM {table}").collect()[0]["c"]
    print(f"STAGE2: rows after delete: {count}", flush=True)
    if count != 2:
        fail(f"expected 2 rows after delete, got {count}")

    rows = spark.sql(
        f"SELECT vendor_id, fare_amount FROM {table} ORDER BY vendor_id, fare_amount"
    ).collect()
    got = [(r["vendor_id"], r["fare_amount"]) for r in rows]
    print(f"STAGE2: data round-trip: {got}", flush=True)
    if got != [(1, 8.0), (1, 12.5)]:
        fail(f"unexpected rows {got}")

    print("STAGE2-OK", flush=True)
finally:
    spark.stop()
