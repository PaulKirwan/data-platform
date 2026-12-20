"""Shared Spark session builder for the workload jobs (DEC-DP-017).

ArchID = "SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME"
@arch-rel: REL-PIPELINES-TELEMETRY-01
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


def run_job(name: str, fn) -> None:
    """Run a pipeline entrypoint and emit OTLP logs, metrics and a span."""
    import time

    try:  # repository / apps image
        from alembic_platform.compute.pipelines.telemetry import emit_log, emit_metric, emit_trace, flush
    except ImportError:  # Spark containers mount apps/pipelines at /opt/pipelines
        from telemetry import emit_log, emit_metric, emit_trace, flush

    arch_id = "SYS-DATA-PLATFORM.CNT-PIPELINES"
    started = time.time_ns()
    try:
        fn()
    except BaseException:
        duration_ms = (time.time_ns() - started) / 1_000_000
        emit_log("pipelines", arch_id, f"{name} failed", severity="ERROR",
                 attributes={"job": name, "duration_ms": round(duration_ms, 3)})
        emit_metric("pipelines", arch_id, "pipeline.job.failed", 1,
                    attributes={"job": name})
        emit_metric("pipelines", arch_id, "pipeline.job.duration", duration_ms,
                    unit="ms", attributes={"job": name, "status": "error"})
        emit_trace("pipelines", arch_id, f"job.{name}", start_ns=started,
                   end_ns=time.time_ns(), attributes={"job": name,
                                                      "status": "error"},
                   status="ERROR")
        raise
    else:
        duration_ms = (time.time_ns() - started) / 1_000_000
        emit_log("pipelines", arch_id, f"{name} ok",
                 attributes={"job": name, "duration_ms": round(duration_ms, 3)})
        emit_metric("pipelines", arch_id, "pipeline.job.duration", duration_ms,
                    unit="ms", attributes={"job": name, "status": "ok"})
        emit_trace("pipelines", arch_id, f"job.{name}", start_ns=started,
                   end_ns=time.time_ns(), attributes={"job": name,
                                                      "status": "ok"})
    finally:
        flush(3.0)
