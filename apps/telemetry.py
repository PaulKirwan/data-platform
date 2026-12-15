"""Compatibility import for the shared OTLP/HTTP telemetry helper.

The implementation lives in :mod:`apps.pipelines.telemetry` so Spark pipeline
containers, which mount only ``apps/pipelines`` at ``/opt/pipelines``, can
``import telemetry`` without mounting the whole ``apps`` tree.
"""

from apps.pipelines.telemetry import (  # noqa: F401
    emit_audit,
    emit_log,
    emit_metric,
    emit_trace,
    endpoint,
    flush,
    install_fastapi,
    record_request,
)
