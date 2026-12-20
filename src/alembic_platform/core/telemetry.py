"""Compatibility import for the shared OTLP/HTTP telemetry helper.

The implementation lives in :mod:`alembic_platform.compute.pipelines.telemetry` so Spark pipeline
containers, which mount only ``apps/pipelines`` at ``/opt/pipelines``, can
``import telemetry`` without mounting the whole ``apps`` tree.
"""

from alembic_platform.compute.pipelines.telemetry import (  # noqa: F401
    emit_audit,
    emit_log,
    emit_metric,
    emit_trace,
    endpoint,
    flush,
    install_fastapi,
    record_request,
)
