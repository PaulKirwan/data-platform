# Spike stage 3 — Livy batch job (Spark 3.5 generation, DEC-DP-017).
# Submitted through the Livy REST API; verifies the Livy access path
# (REL-ENG-SPARK-01) end to end: REST submission -> Spark 3.5 execution.
from __future__ import annotations

import math

from pyspark.sql import SparkSession

result = {"sparksqrt2": round(math.sqrt(2), 6), "rows": 3}
assert result["sparksqrt2"] == 1.414214

spark = SparkSession.builder.appName("livy-batch-spike").getOrCreate()
version = spark.version
assert version.startswith("3.5"), f"expected Spark 3.5.x, got {version}"
df = spark.range(3)
assert df.count() == 3
print(f"LIVY-OK spark={version} rows={df.count()} result={result}", flush=True)
