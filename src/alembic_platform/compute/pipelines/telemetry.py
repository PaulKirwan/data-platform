"""Minimal OTLP/HTTP telemetry emitter for the platform services.

The platform contract is OTLP to the collector, which exports JSON envelopes
to Kafka (``telemetry.live.{logs,metrics,traces,audit}``).  This module keeps
the producer side dependency-free: it builds OTLP JSON payloads with the
standard library and posts them to the collector's HTTP receiver.

Emission is asynchronous and fail-open.  A missing collector must never make a
request or a job fail, so payloads go through a bounded queue and transport
errors are swallowed.  Call :func:`flush` in tests to wait for the queue.

Architecture annotations for the first instrumented batch live in the service
modules and ``tests/observability/test_telemetry.py``; this helper is transport only.
"""

from __future__ import annotations

import json
import os
import queue
import secrets
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Mapping

SCOPE_NAME = "data-platform.telemetry"
SCOPE_VERSION = "1.0.0"
SEVERITY = {
    "TRACE": (1, 1),
    "DEBUG": (5, 5),
    "INFO": (9, 9),
    "WARN": (13, 13),
    "WARNING": (13, 13),
    "ERROR": (17, 17),
    "FATAL": (21, 21),
}

_queue: "queue.Queue[tuple[str, dict[str, Any]]]" = queue.Queue(maxsize=2048)
_worker: threading.Thread | None = None
_worker_lock = threading.Lock()


def endpoint() -> str:
    return os.environ.get(
        "OTEL_EXPORTER_OTLP_ENDPOINT", "http://otel-collector:4318"
    ).rstrip("/")


def _timeout() -> float:
    try:
        return float(os.environ.get("OTEL_EXPORTER_OTLP_TIMEOUT", "1.0"))
    except ValueError:
        return 1.0


def _now_ns() -> int:
    return time.time_ns()


def _value(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        return {"intValue": str(value)}
    if isinstance(value, float):
        return {"doubleValue": value}
    return {"stringValue": str(value)}


def _attributes(values: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    return [
        {"key": str(key), "value": _value(value)}
        for key, value in (values or {}).items()
        if value is not None
    ]


def _resource(service: str, arch_id: str) -> dict[str, Any]:
    return {
        "attributes": _attributes(
            {
                "service.name": service,
                "service.namespace": "data-platform",
                "service.instance.id": str(os.getpid()),
                "d4.arch_id": arch_id,
                "telemetry.sdk.name": "data-platform-otlp",
                "telemetry.sdk.language": "python",
            }
        )
    }


def _post(path: str, payload: dict[str, Any]) -> None:
    base = endpoint()
    if not base:
        return
    request = urllib.request.Request(
        f"{base}{path}",
        data=json.dumps(payload, separators=(",", ":")).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=_timeout()) as response:
        response.read(1)


def _run() -> None:
    while True:
        path, payload = _queue.get()
        try:
            _post(path, payload)
        except (OSError, urllib.error.URLError, ValueError):
            pass
        finally:
            _queue.task_done()


def _ensure_worker() -> None:
    global _worker
    with _worker_lock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(
                target=_run, name="otlp-exporter", daemon=True
            )
            _worker.start()


def _send(path: str, payload: dict[str, Any]) -> bool:
    if not endpoint():
        return False
    _ensure_worker()
    try:
        _queue.put_nowait((path, payload))
        return True
    except queue.Full:
        return False


def flush(timeout: float = 5.0) -> bool:
    """Wait for queued payloads; returns False if the timeout expires."""
    if _worker is None:
        return True
    deadline = time.monotonic() + timeout
    while _queue.unfinished_tasks:
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.01)
    return True


def emit_log(
    service: str,
    arch_id: str,
    body: str,
    *,
    severity: str = "INFO",
    attributes: Mapping[str, Any] | None = None,
    kind: str = "log",
    trace_id: str | None = None,
    span_id: str | None = None,
) -> bool:
    number, _ = SEVERITY.get(severity.upper(), SEVERITY["INFO"])
    record: dict[str, Any] = {
        "timeUnixNano": str(_now_ns()),
        "observedTimeUnixNano": str(_now_ns()),
        "severityNumber": number,
        "severityText": severity.upper(),
        "body": {"stringValue": body},
        "attributes": _attributes({"kind": kind, **(attributes or {})}),
    }
    if trace_id:
        record["traceId"] = trace_id
    if span_id:
        record["spanId"] = span_id
    payload = {
        "resourceLogs": [
            {
                "resource": _resource(service, arch_id),
                "scopeLogs": [
                    {
                        "scope": {"name": SCOPE_NAME, "version": SCOPE_VERSION},
                        "logRecords": [record],
                    }
                ],
            }
        ]
    }
    return _send("/v1/logs", payload)


def emit_audit(
    service: str,
    arch_id: str,
    action: str,
    *,
    attributes: Mapping[str, Any] | None = None,
) -> bool:
    return emit_log(
        service,
        arch_id,
        action,
        severity="INFO",
        attributes=attributes,
        kind="audit",
    )


def emit_metric(
    service: str,
    arch_id: str,
    name: str,
    value: float,
    *,
    unit: str = "1",
    attributes: Mapping[str, Any] | None = None,
) -> bool:
    point = {
        "attributes": _attributes(attributes),
        "timeUnixNano": str(_now_ns()),
        "asDouble": float(value),
    }
    payload = {
        "resourceMetrics": [
            {
                "resource": _resource(service, arch_id),
                "scopeMetrics": [
                    {
                        "scope": {"name": SCOPE_NAME, "version": SCOPE_VERSION},
                        "metrics": [
                            {
                                "name": name,
                                "unit": unit,
                                "gauge": {"dataPoints": [point]},
                            }
                        ],
                    }
                ],
            }
        ]
    }
    return _send("/v1/metrics", payload)


def emit_trace(
    service: str,
    arch_id: str,
    name: str,
    *,
    start_ns: int | None = None,
    end_ns: int | None = None,
    attributes: Mapping[str, Any] | None = None,
    status: str = "OK",
) -> tuple[str, str] | None:
    trace_id = secrets.token_hex(16)
    span_id = secrets.token_hex(8)
    start = start_ns or _now_ns()
    end = end_ns or start
    span = {
        "traceId": trace_id,
        "spanId": span_id,
        "name": name,
        "kind": 2,
        "startTimeUnixNano": str(start),
        "endTimeUnixNano": str(max(start, end)),
        "attributes": _attributes(attributes),
        "status": {"code": 1 if status.upper() == "OK" else 2},
    }
    payload = {
        "resourceSpans": [
            {
                "resource": _resource(service, arch_id),
                "scopeSpans": [
                    {
                        "scope": {"name": SCOPE_NAME, "version": SCOPE_VERSION},
                        "spans": [span],
                    }
                ],
            }
        ]
    }
    return (trace_id, span_id) if _send("/v1/traces", payload) else None


def record_request(
    service: str,
    arch_id: str,
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
) -> None:
    """Emit one log, metric and span for an HTTP request."""
    span = emit_trace(
        service,
        arch_id,
        f"{method} {path}",
        attributes={
            "http.method": method,
            "http.route": path,
            "http.status_code": status_code,
        },
        status="ERROR" if status_code >= 500 else "OK",
    )
    trace_id, span_id = span if span else (None, None)
    emit_log(
        service,
        arch_id,
        f"{method} {path} {status_code}",
        severity="ERROR" if status_code >= 500 else "INFO",
        attributes={
            "http.method": method,
            "http.route": path,
            "http.status_code": status_code,
            "http.duration_ms": round(duration_ms, 3),
        },
        trace_id=trace_id,
        span_id=span_id,
    )
    emit_metric(
        service,
        arch_id,
        "http.server.request.duration",
        duration_ms,
        unit="ms",
        attributes={
            "http.method": method,
            "http.route": path,
            "http.status_code": status_code,
        },
    )


def install_fastapi(app: Any, service: str, arch_id: str) -> Any:
    """Install request telemetry middleware on a FastAPI application."""

    @app.middleware("http")
    async def otlp_middleware(request: Any, call_next: Any) -> Any:
        if request.url.path in {"/metrics"}:
            return await call_next(request)
        start = time.time_ns()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration_ms = (time.time_ns() - start) / 1_000_000
            try:
                record_request(
                    service,
                    arch_id,
                    request.method,
                    request.url.path,
                    status_code,
                    duration_ms,
                )
            except Exception:  # noqa: BLE001 - telemetry is fail-open
                pass

    return app
