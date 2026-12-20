"""Unit tests for the infrastructure telemetry agent helpers."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from alembic_platform.observability import telemetry_agent  # noqa: E402


class _FakeResponse:
    def __init__(self, data: bytes):
        self.data = data
        self.offset = 0

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            size = len(self.data) - self.offset
        chunk = self.data[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


def _frame(stream: int, text: str) -> bytes:
    payload = text.encode()
    return bytes([stream, 0, 0, 0]) + len(payload).to_bytes(4, "big") + payload


def test_docker_log_frames_decode_per_stream() -> None:
    data = _frame(1, "hello\n") + _frame(2, "boom\n")
    assert list(telemetry_agent.iter_docker_log_lines(_FakeResponse(data))) == [
        ("stdout", "hello"),
        ("stderr", "boom"),
    ]


def test_timestamp_prefix_is_split() -> None:
    stamp, message = telemetry_agent._split_log_line(
        "2026-12-15T10:00:00.000000000Z broker ready"
    )
    assert stamp == "2026-12-15T10:00:00.000000000Z"
    assert message == "broker ready"
    assert telemetry_agent._split_log_line("plain line") == (None, "plain line")


def test_docker_stats_are_converted_to_gauges() -> None:
    values = telemetry_agent.parse_stats(
        {
            "cpu_stats": {
                "cpu_usage": {"total_usage": 200},
                "system_cpu_usage": 2000,
                "online_cpus": 2,
            },
            "precpu_stats": {
                "cpu_usage": {"total_usage": 100},
                "system_cpu_usage": 1000,
            },
            "memory_stats": {"usage": 1024, "limit": 4096},
            "networks": {"eth0": {"rx_bytes": 10, "tx_bytes": 20}},
            "pids_stats": {"current": 3},
        }
    )
    assert values["cpu_percent"] == 20.0
    assert values["memory_usage_bytes"] == 1024
    assert values["memory_limit_bytes"] == 4096
    assert values["network_rx_bytes"] == 10
    assert values["network_tx_bytes"] == 20
    assert values["pids"] == 3


def test_probe_failure_is_returned_as_data() -> None:
    ok, detail, started, ended, duration = telemetry_agent.probe_once(
        {"tcp": "127.0.0.1:1"}, timeout=0.2
    )
    assert ok is False
    assert detail
    assert ended >= started
    assert duration >= 0


def test_targets_cover_the_infrastructure_containers() -> None:
    targets = telemetry_agent.load_targets(
        str(Path(__file__).resolve().parents[2] / "iac" / "observability" / "otel" / "infra-targets.yaml")
    )
    services = {target["service"] for target in targets}
    assert {
        "kafka", "flink", "kyuubi", "spark", "unitycatalog", "grafana",
        "prometheus", "lakehouse", "idp", "notebooks", "lineage", "supabase",
        "webapp",
    } <= services
