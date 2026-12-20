"""Infrastructure telemetry agent (Docker log + stats + probe exporter).

The Python services emit OTLP directly.  The JVM/Go infrastructure containers
do not all have OTLP exporters, so this sidecar reads their real Docker logs
and container statistics through the Docker Engine API and runs lightweight
availability probes:

- logs: every stdout/stderr line from the configured Compose services;
- metrics: container CPU, memory, network and PID gauges plus probe up/latency;
- traces: one availability-probe span per target per interval.

It is read-only with respect to the Docker API (GET endpoints only).  Probes
and container stats are scheduled in background threads; failures are logged
but never stop the agent.
"""

from __future__ import annotations

import http.client
import json
import os
import signal
import socket
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterator

import yaml

try:  # container layout: /app/src/alembic_platform/core/telemetry.py
    from alembic_platform.core.telemetry import emit_log, emit_metric, emit_trace
except ImportError:  # direct invocation from a repo checkout
    from telemetry import emit_log, emit_metric, emit_trace

DOCKER_SOCKET = os.environ.get("DOCKER_SOCKET", "/var/run/docker.sock")
TARGETS_FILE = os.environ.get("TELEMETRY_TARGETS", "/etc/telemetry/targets.yaml")
PROBE_INTERVAL = float(os.environ.get("TELEMETRY_PROBE_INTERVAL", "20"))
STATS_INTERVAL = float(os.environ.get("TELEMETRY_STATS_INTERVAL", "20"))
LOG_RECONNECT_SECONDS = float(os.environ.get("TELEMETRY_LOG_RECONNECT", "3"))


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, socket_path: str, timeout: float | None = 10):
        super().__init__("localhost", timeout=timeout)
        self.socket_path = socket_path

    def connect(self) -> None:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        if self.timeout is not None:
            sock.settimeout(self.timeout)
        sock.connect(self.socket_path)
        self.sock = sock


class DockerClient:
    def __init__(self, socket_path: str = DOCKER_SOCKET):
        self.socket_path = socket_path

    def get_json(self, path: str, timeout: float = 10) -> Any:
        conn = UnixHTTPConnection(self.socket_path, timeout=timeout)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            body = response.read()
            if response.status != 200:
                raise RuntimeError(f"Docker API {path}: HTTP {response.status}")
            return json.loads(body)
        finally:
            conn.close()

    def open_logs(self, container_id: str, since: int):
        conn = UnixHTTPConnection(self.socket_path, timeout=None)
        path = (
            f"/containers/{container_id}/logs?"
            "follow=1&stdout=1&stderr=1&timestamps=1&"
            f"since={since}"
        )
        conn.request("GET", path)
        response = conn.getresponse()
        if response.status != 200:
            conn.close()
            raise RuntimeError(f"Docker logs: HTTP {response.status}")
        return conn, response

    def find_container(self, service: str) -> str | None:
        filters = urllib.parse.urlencode(
            {"filters": json.dumps({"label": [f"com.docker.compose.service={service}"]})}
        )
        containers = self.get_json(f"/containers/json?all=0&{filters}")
        if not containers:
            return None
        containers.sort(key=lambda item: (item.get("Names") or [""])[0])
        return containers[0]["Id"]

    def stats(self, container_id: str) -> dict[str, Any]:
        return self.get_json(
            f"/containers/{container_id}/stats?stream=0", timeout=20
        )


def _read_exact(response: http.client.HTTPResponse, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        part = response.read(size - len(chunks))
        if not part:
            break
        chunks.extend(part)
    return bytes(chunks)


def iter_docker_log_lines(
    response: http.client.HTTPResponse,
) -> Iterator[tuple[str, str]]:
    """Yield (stream, line) from Docker's multiplexed log stream."""
    while True:
        header = _read_exact(response, 8)
        if len(header) < 8:
            return
        stream = {1: "stdout", 2: "stderr"}.get(header[0], "stdout")
        size = int.from_bytes(header[4:8], "big")
        if size > 4 * 1024 * 1024:
            return
        payload = _read_exact(response, size)
        if not payload:
            return
        text = payload.decode("utf-8", errors="replace")
        for line in text.splitlines():
            if line:
                yield stream, line


def _split_log_line(line: str) -> tuple[str | None, str]:
    """Split Docker's --timestamps prefix from the log message."""
    if " " in line and line[:4].isdigit() and "T" in line[:30]:
        stamp, message = line.split(" ", 1)
        return stamp, message
    return None, line


def parse_stats(stats: dict[str, Any]) -> dict[str, float]:
    cpu = stats.get("cpu_stats") or {}
    previous = stats.get("precpu_stats") or {}
    cpu_usage = cpu.get("cpu_usage") or {}
    previous_usage = previous.get("cpu_usage") or {}
    cpu_delta = float(cpu_usage.get("total_usage") or 0) - float(
        previous_usage.get("total_usage") or 0
    )
    system_delta = float(cpu.get("system_cpu_usage") or 0) - float(
        previous.get("system_cpu_usage") or 0
    )
    online = cpu.get("online_cpus") or len(cpu_usage.get("percpu_usage") or []) or 1
    cpu_percent = (
        max(0.0, (cpu_delta / system_delta) * float(online) * 100.0)
        if system_delta > 0 and cpu_delta > 0
        else 0.0
    )
    memory = stats.get("memory_stats") or {}
    networks = stats.get("networks") or {}
    rx_bytes = sum(
        float((item or {}).get("rx_bytes") or 0) for item in networks.values()
    )
    tx_bytes = sum(
        float((item or {}).get("tx_bytes") or 0) for item in networks.values()
    )
    return {
        "cpu_percent": cpu_percent,
        "memory_usage_bytes": float(memory.get("usage") or 0),
        "memory_limit_bytes": float(memory.get("limit") or 0),
        "network_rx_bytes": rx_bytes,
        "network_tx_bytes": tx_bytes,
        "pids": float((stats.get("pids_stats") or {}).get("current") or 0),
    }


def probe_once(spec: dict[str, str], timeout: float = 3.0) -> tuple[bool, str, int, int, float]:
    started = time.time_ns()
    ok = False
    detail = ""
    try:
        if "http" in spec:
            with urllib.request.urlopen(spec["http"], timeout=timeout) as response:
                status = getattr(response, "status", 200)
                ok = 100 <= int(status) < 500
                detail = f"http {status}"
        elif "tcp" in spec:
            host, port = spec["tcp"].rsplit(":", 1)
            with socket.create_connection((host, int(port)), timeout=timeout):
                ok = True
                detail = f"tcp {host}:{port}"
        else:
            detail = "unsupported probe"
    except Exception as exc:  # noqa: BLE001 - probe failure is telemetry data
        detail = str(exc)
    ended = time.time_ns()
    return ok, detail, started, ended, (ended - started) / 1_000_000


def _log_follower(
    target: dict[str, Any], container_service: str, docker: DockerClient,
    stop: threading.Event,
) -> None:
    service = target["service"]
    arch_id = target["arch_id"]
    while not stop.is_set():
        container_id = None
        try:
            container_id = docker.find_container(container_service)
        except Exception as exc:  # noqa: BLE001
            print(f"telemetry-agent: docker lookup {container_service}: {exc}",
                  file=sys.stderr, flush=True)
        if not container_id:
            stop.wait(LOG_RECONNECT_SECONDS)
            continue
        conn = None
        try:
            conn, response = docker.open_logs(container_id, since=int(time.time()))
            print(f"telemetry-agent: tailing logs {container_service}",
                  flush=True)
            for stream, line in iter_docker_log_lines(response):
                if stop.is_set():
                    break
                stamp, message = _split_log_line(line)
                attrs: dict[str, Any] = {
                    "container": container_service,
                    "stream": stream,
                }
                if stamp:
                    attrs["log.timestamp"] = stamp
                emit_log(service, arch_id, message,
                         severity="ERROR" if "ERROR" in message or "FATAL" in message
                         else "INFO",
                         attributes=attrs)
            response.close()
        except Exception as exc:  # noqa: BLE001
            if not stop.is_set():
                print(f"telemetry-agent: log stream {container_service}: {exc}",
                      file=sys.stderr, flush=True)
        finally:
            if conn is not None:
                conn.close()
        stop.wait(LOG_RECONNECT_SECONDS)


def _stats_worker(
    target: dict[str, Any], container_service: str, docker: DockerClient,
    stop: threading.Event,
) -> None:
    service = target["service"]
    arch_id = target["arch_id"]
    while not stop.is_set():
        try:
            container_id = docker.find_container(container_service)
            if container_id:
                values = parse_stats(docker.stats(container_id))
                attrs = {"container": container_service}
                emit_metric(service, arch_id, "container.cpu.percent",
                            values["cpu_percent"], unit="%", attributes=attrs)
                emit_metric(service, arch_id, "container.memory.usage.bytes",
                            values["memory_usage_bytes"], unit="By",
                            attributes=attrs)
                emit_metric(service, arch_id, "container.memory.limit.bytes",
                            values["memory_limit_bytes"], unit="By",
                            attributes=attrs)
                emit_metric(service, arch_id, "container.network.rx.bytes",
                            values["network_rx_bytes"], unit="By",
                            attributes=attrs)
                emit_metric(service, arch_id, "container.network.tx.bytes",
                            values["network_tx_bytes"], unit="By",
                            attributes=attrs)
                emit_metric(service, arch_id, "container.pids", values["pids"],
                            unit="1", attributes=attrs)
        except Exception as exc:  # noqa: BLE001
            if not stop.is_set():
                print(f"telemetry-agent: stats {container_service}: {exc}",
                      file=sys.stderr, flush=True)
        stop.wait(STATS_INTERVAL)


def _probe_worker(
    target: dict[str, Any], stop: threading.Event,
) -> None:
    service = target["service"]
    arch_id = target["arch_id"]
    spec = target["probe"]
    last_ok: bool | None = None
    while not stop.is_set():
        ok, detail, started, ended, duration_ms = probe_once(spec)
        attrs = {"probe.target": detail, "probe.ok": ok}
        emit_metric(service, arch_id, "probe.up", 1.0 if ok else 0.0,
                    unit="1", attributes={"target": next(iter(spec.values()))})
        emit_metric(service, arch_id, "probe.duration_ms", duration_ms,
                    unit="ms", attributes={"target": next(iter(spec.values()))})
        emit_trace(
            service, arch_id, f"probe.{service}",
            start_ns=started, end_ns=ended,
            attributes=attrs,
            status="OK" if ok else "ERROR",
        )
        if last_ok is None or last_ok != ok:
            emit_log(
                service, arch_id,
                f"probe {detail}" if ok else f"probe failed: {detail}",
                severity="INFO" if ok else "ERROR",
                attributes=attrs,
            )
            last_ok = ok
        stop.wait(PROBE_INTERVAL)


def load_targets(path: str = TARGETS_FILE) -> list[dict[str, Any]]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return list((data or {}).get("targets") or [])


def main() -> int:
    targets = load_targets()
    docker = DockerClient()
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    print(
        f"telemetry-agent: starting targets={len(targets)} "
        f"probe_interval={PROBE_INTERVAL}s stats_interval={STATS_INTERVAL}s",
        flush=True,
    )
    for target in targets:
        for container in target.get("containers") or []:
            threading.Thread(
                target=_log_follower,
                args=(target, container, docker, stop),
                name=f"logs-{target['service']}-{container}",
                daemon=True,
            ).start()
            threading.Thread(
                target=_stats_worker,
                args=(target, container, docker, stop),
                name=f"stats-{target['service']}-{container}",
                daemon=True,
            ).start()
        if target.get("probe"):
            threading.Thread(
                target=_probe_worker,
                args=(target, stop),
                name=f"probe-{target['service']}",
                daemon=True,
            ).start()
    while not stop.is_set():
        stop.wait(60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
