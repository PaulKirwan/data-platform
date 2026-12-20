"""Chaos Harness HTTP API (CNT-CHAOS.CMP-ROLLER).

The API complements the full ``scripts/operations/drill.sh`` harness with bounded,
IdP/RBAC-gated recovery drills that the Portal control plane can trigger.
It uses the Docker Engine socket (already required by the chaos harness) and
verifies recovery through the affected service's own health endpoint or job
metadata.

Endpoints (all except /health require a Dex bearer token; mutations require
the operator role):

  GET  /health
  GET  /drills
  POST /drills/{name}          start a drill (202 + run id)
  GET  /drills/runs/{run_id}   inspect a drill run
  GET  /services               list compose services and their container state
  POST /services/{name}/{action}  start/stop/restart a compose service

ArchID = "SYS-DATA-PLATFORM.CNT-CHAOS.CMP-ROLLER"
"""
from __future__ import annotations

import datetime as dt
import json
import os
import socket
import threading
import time
import urllib.error
import urllib.request
import uuid
from typing import Any, Callable

from fastapi import FastAPI, HTTPException, Request

from alembic_platform.core.authz import AuthError, Principal, authenticate_header, require_role
from alembic_platform.core.telemetry import emit_audit, emit_log, emit_metric, flush, install_fastapi

PROJECT = os.environ.get("COMPOSE_PROJECT_NAME", "data-platform")
ARCH_ID = "SYS-DATA-PLATFORM.CNT-CHAOS.CMP-ROLLER"

DRILLS: dict[str, str] = {
    "uc": "Kill Unity Catalog, restart and verify catalog metadata survives (PostgreSQL).",
    "kafka": "Kill Kafka, restart and verify the broker API responds.",
    "lakehouse": "Kill the lakehouse, restart and verify an object survives.",
    "spark-connect": "Kill Spark Connect, restart and verify the gRPC port returns.",
    "dagster": "Kill Dagster webserver + daemon, restart and verify scheduler state and schedule.",
}
SERVICE_ACTIONS = {"start", "stop", "restart"}

_RUNS: dict[str, dict[str, Any]] = {}
_RUNS_LOCK = threading.Lock()
MAX_RUNS = 50

app = FastAPI(title="Chaos Harness API")
install_fastapi(app, "chaos", ARCH_ID)


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _principal(request: Request) -> Principal:
    try:
        return authenticate_header(request.headers.get("authorization"))
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


def _operator(request: Request) -> Principal:
    principal = _principal(request)
    try:
        require_role(principal, "operator")
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return principal


def _client() -> Any:
    import docker  # lazy: host unit tests do not install the Docker SDK

    return docker.from_env()


def _container(service: str) -> Any:
    filters = {
        "label": [
            f"com.docker.compose.project={PROJECT}",
            f"com.docker.compose.service={service}",
        ]
    }
    containers = _client().containers.list(all=True, filters=filters)
    if not containers:
        raise RuntimeError(f"compose service {service!r} has no container in project {PROJECT!r}")
    return containers[0]


def _wait(predicate: Callable[[], Any], timeout: float = 60.0, interval: float = 1.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if predicate():
                return True
        except Exception:  # noqa: BLE001 - transient probes are expected during restarts
            pass
        time.sleep(interval)
    try:
        return bool(predicate())
    except Exception:  # noqa: BLE001
        return False


def _http_request(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
    timeout: float = 3.0,
) -> tuple[int | None, bytes]:
    request = urllib.request.Request(
        url, data=data, headers=headers or {}, method=method
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except (urllib.error.URLError, OSError, ValueError):
        return None, b""


def _http_status(url: str, *, headers: dict[str, str] | None = None) -> int | None:
    status, _ = _http_request(url, headers=headers, timeout=2.0)
    return status


def _tcp_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=2.0):
            return True
    except OSError:
        return False


def _add(checks: list[dict[str, Any]], name: str, passed: bool, detail: str = "") -> None:
    checks.append({"name": name, "passed": bool(passed), "detail": detail})


def _stop(service: str) -> Any:
    container = _container(service)
    container.kill()
    if not _wait(lambda: _container(service).status != "running", timeout=15):
        raise RuntimeError(f"{service} still reports running after kill")
    container.reload()
    return container


def _start(service: str) -> Any:
    container = _container(service)
    container.start()
    return container


def _wait_http(
    url: str,
    *,
    accept: tuple[int, ...] = (200,),
    headers: dict[str, str] | None = None,
    timeout: float = 60.0,
) -> bool:
    return _wait(lambda: _http_status(url, headers=headers) in accept, timeout=timeout)


def drill_uc(checks: list[dict[str, Any]]) -> None:
    container = _stop("unitycatalog")
    _add(
        checks,
        "Unity Catalog stopped answering while killed",
        _wait(lambda: _http_status("http://unitycatalog:8080/api/2.1/unity-catalog/catalogs") is None, timeout=15),
    )
    container.start()
    up = _wait_http(
        "http://unitycatalog:8080/api/2.1/unity-catalog/catalogs",
        accept=(200, 401),
        timeout=60,
    )
    _add(checks, "Unity Catalog recovered after restart", up)

    token_result = container.exec_run("cat etc/conf/token.txt")
    token = token_result.output.decode(errors="replace").strip() if token_result.exit_code == 0 else ""
    if not token:
        _add(checks, "catalog metadata survived the crash (PostgreSQL)", False, "could not read UC admin token")
        return
    status, body = _http_request(
        "http://unitycatalog:8080/api/2.1/unity-catalog/catalogs",
        headers={"Authorization": f"Bearer {token}"},
    )
    catalogs: list[str] = []
    if status == 200:
        try:
            catalogs = [c.get("name", "") for c in json.loads(body).get("catalogs", [])]
        except (ValueError, AttributeError):
            catalogs = []
    _add(
        checks,
        "catalog metadata survived the crash (PostgreSQL)",
        "platform" in catalogs,
        f"catalogs={catalogs}",
    )


def drill_kafka(checks: list[dict[str, Any]]) -> None:
    container = _stop("kafka")
    _add(checks, "Kafka stopped while killed", container.status != "running")
    container.start()

    def broker_ok() -> bool:
        result = container.exec_run(
            [
                "/bin/sh",
                "-c",
                "/opt/kafka/bin/kafka-broker-api-versions.sh --bootstrap-server localhost:9092 >/dev/null 2>&1",
            ]
        )
        return result.exit_code == 0

    _add(checks, "Kafka broker recovered after kill", _wait(broker_ok, timeout=90, interval=2))


def drill_lakehouse(checks: list[dict[str, Any]]) -> None:
    container = _container("lakehouse")
    marker = f"chaos-api-{int(time.time())}"
    write_result = container.exec_run(
        [
            "/bin/sh",
            "-c",
            "mc alias set l http://localhost:9000 \"$MINIO_ROOT_USER\" \"$MINIO_ROOT_PASSWORD\" >/dev/null 2>&1 "
            f"&& echo '{marker}' | mc pipe l/lakehouse/.spike/{marker} >/dev/null",
        ]
    )
    _add(checks, "lakehouse marker written before kill", write_result.exit_code == 0)
    container = _stop("lakehouse")
    _add(
        checks,
        "lakehouse stopped answering while killed",
        _wait(lambda: _http_status("http://lakehouse:9000/minio/health/live") is None, timeout=15),
    )
    container.start()
    up = _wait_http("http://lakehouse:9000/minio/health/live", timeout=60)
    _add(checks, "lakehouse recovered after restart", up)
    stat_result = container.exec_run(
        [
            "/bin/sh",
            "-c",
            "mc alias set l http://localhost:9000 \"$MINIO_ROOT_USER\" \"$MINIO_ROOT_PASSWORD\" >/dev/null 2>&1 "
            f"&& mc stat l/lakehouse/.spike/{marker} >/dev/null 2>&1",
        ]
    )
    _add(checks, "object survived the lakehouse crash", stat_result.exit_code == 0)


def drill_spark_connect(checks: list[dict[str, Any]]) -> None:
    container = _stop("spark-connect")
    _add(checks, "Spark Connect stopped while killed", container.status != "running")
    container.start()
    _add(
        checks,
        "Spark Connect gRPC port recovered",
        _wait(lambda: _tcp_open("spark-connect", 15002), timeout=90, interval=2),
    )


def _dagster_status() -> tuple[bool, list[str], list[str]]:
    query = (
        "{ repositoriesOrError { __typename ... on RepositoryConnection { nodes { "
        "jobs { name } schedules { name cronSchedule executionTimezone } } } "
        "... on PythonError { message } } }"
    )
    status, body = _http_request(
        "http://dagster:3000/graphql",
        method="POST",
        headers={"Content-Type": "application/json"},
        data=json.dumps({"query": query}).encode(),
        timeout=5.0,
    )
    if status != 200:
        return False, [], []
    try:
        nodes = json.loads(body)["data"]["repositoriesOrError"]["nodes"]
    except (KeyError, TypeError, ValueError):
        return False, [], []
    jobs = sorted({job["name"] for node in nodes for job in node.get("jobs", [])})
    schedules = sorted({sched["name"] for node in nodes for sched in node.get("schedules", [])})
    return True, jobs, schedules


def drill_dagster(checks: list[dict[str, Any]]) -> None:
    dagster = _stop("dagster")
    daemon = _stop("dagster-daemon")
    _add(
        checks,
        "Dagster webserver stopped answering while killed",
        _wait(lambda: _http_status("http://dagster:3000/server_info") is None, timeout=15),
    )
    dagster.start()
    daemon.start()
    up = _wait_http("http://dagster:3000/server_info", timeout=90)
    _add(checks, "Dagster webserver recovered after crash", up)
    ready = _wait(lambda: _dagster_status()[0], timeout=60, interval=2)
    _, jobs, schedules = _dagster_status() if ready else (False, [], [])
    _add(
        checks,
        "scheduler recovered its job and daily schedule registration",
        "daily_platform_schedule" in schedules and "ontology_rebuild_job" in jobs,
        f"jobs={jobs} schedules={schedules}",
    )
    _add(
        checks,
        "Dagster daemon is running after restart",
        _container("dagster-daemon").status == "running",
    )


DRILL_FUNCTIONS: dict[str, Callable[[list[dict[str, Any]]], None]] = {
    "uc": drill_uc,
    "kafka": drill_kafka,
    "lakehouse": drill_lakehouse,
    "spark-connect": drill_spark_connect,
    "dagster": drill_dagster,
}


def _update_run(run_id: str, **changes: Any) -> dict[str, Any]:
    with _RUNS_LOCK:
        run = _RUNS[run_id]
        run.update(changes)
        return dict(run)


def _execute_run(run_id: str, name: str) -> None:
    checks: list[dict[str, Any]] = []
    try:
        DRILL_FUNCTIONS[name](checks)
        passed = bool(checks) and all(item["passed"] for item in checks)
        status = "passed" if passed else "failed"
        _update_run(run_id, status=status, completed_at=_now(), checks=checks)
        emit_metric(
            "chaos", ARCH_ID, "chaos.drill.passed",
            sum(1 for item in checks if item["passed"]),
            attributes={"drill": name, "status": status},
        )
        emit_log(
            "chaos", ARCH_ID, f"chaos api drill {status}",
            severity="INFO" if passed else "ERROR",
            attributes={"drill": name, "status": status,
                        "passed": sum(1 for item in checks if item["passed"]),
                        "failed": sum(1 for item in checks if not item["passed"])},
        )
        emit_audit(
            "chaos", ARCH_ID, f"chaos api drill {status}",
            attributes={"drill": name, "status": status, "run_id": run_id},
        )
    except Exception as exc:  # noqa: BLE001 - report drill failure as evidence
        checks.append({"name": "drill execution", "passed": False, "detail": str(exc)})
        _update_run(run_id, status="failed", completed_at=_now(), checks=checks)
        emit_log(
            "chaos", ARCH_ID, f"chaos api drill failed: {exc}",
            severity="ERROR", attributes={"drill": name, "status": "failed"},
        )
    finally:
        flush(3.0)


def _service_inventory() -> list[dict[str, Any]]:
    containers = _client().containers.list(
        all=True,
        filters={"label": [f"com.docker.compose.project={PROJECT}"]},
    )
    services = []
    for container in containers:
        service = (container.labels or {}).get("com.docker.compose.service", "")
        if not service:
            continue
        services.append({"service": service, "status": container.status})
    return sorted(services, key=lambda item: item["service"])


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "project": PROJECT}


@app.get("/drills")
def list_drills(request: Request) -> dict:
    principal = _principal(request)
    with _RUNS_LOCK:
        runs = sorted(_RUNS.values(), key=lambda item: item["started_at"], reverse=True)[:20]
    return {
        "drills": [{"name": name, "description": desc} for name, desc in DRILLS.items()],
        "runs": runs,
        "principal": {"subject": principal.subject, "audience": principal.audience, "role": principal.role},
    }


@app.post("/drills/{name}", status_code=202)
def start_drill(name: str, request: Request) -> dict:
    principal = _operator(request)
    if name not in DRILLS:
        raise HTTPException(status_code=404, detail=f"unknown drill: {name}")
    run_id = f"drill-{uuid.uuid4().hex[:12]}"
    run = {
        "id": run_id,
        "drill": name,
        "status": "running",
        "started_at": _now(),
        "completed_at": None,
        "requested_by": principal.audience or principal.subject,
        "checks": [],
    }
    with _RUNS_LOCK:
        if len(_RUNS) >= MAX_RUNS:
            oldest = min(_RUNS, key=lambda key: _RUNS[key]["started_at"])
            del _RUNS[oldest]
        _RUNS[run_id] = run
    emit_audit(
        "chaos", ARCH_ID, f"chaos api drill requested",
        attributes={"drill": name, "run_id": run_id, "actor": principal.audience or principal.subject},
    )
    threading.Thread(target=_execute_run, args=(run_id, name), daemon=True).start()
    return dict(run)


@app.get("/drills/runs/{run_id}")
def get_drill_run(run_id: str, request: Request) -> dict:
    _principal(request)
    with _RUNS_LOCK:
        run = _RUNS.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="drill run not found")
    return dict(run)


@app.get("/services")
def list_services(request: Request) -> dict:
    _principal(request)
    return {"services": _service_inventory()}


@app.post("/services/{name}/{action}")
def service_action(name: str, action: str, request: Request) -> dict:
    principal = _operator(request)
    if action not in SERVICE_ACTIONS:
        raise HTTPException(status_code=400, detail=f"unsupported action: {action}")
    if name == "chaos-api":
        raise HTTPException(status_code=400, detail="chaos-api cannot control itself")
    try:
        container = _container(name)
    except RuntimeError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if action == "stop":
        container.stop(timeout=10)
    elif action == "start":
        container.start()
    else:
        container.restart(timeout=10)
    container.reload()
    emit_audit(
        "chaos", ARCH_ID, f"service {action}",
        attributes={"service": name, "actor": principal.audience or principal.subject, "status": container.status},
    )
    return {"service": name, "action": action, "status": container.status}
