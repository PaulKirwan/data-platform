# Telemetry Schema (v0.1 — defined before build, DEC-DP-012)

The platform's own telemetry is business data: it flows through Kafka, lands
in Iceberg tables, and is queried like any other governed data. This schema
is the contract for the Telemetry Collector's Kafka export and the Telemetry
Pipeline's landing step. It must be implemented before any pipeline or
dashboard work.

## Topics

| Topic | Content | Retention |
| :--- | :--- | :--- |
| `telemetry.live.logs` | log records (redacted) | 7 days |
| `telemetry.live.metrics` | metric points | 7 days |
| `telemetry.live.traces` | spans | 7 days |
| `telemetry.live.audit` | access-audit envelopes (e.g. captured UC server logs) | 30 days |
| `telemetry.replay.*` | replayed windows, mirrored live-topic shapes | 7 days |

Replay topics are name-isolated; every replayed record carries
`replay_id`/`is_replay` (DEC-DP-008). The Telemetry Pipeline consumes
`telemetry.live.*` only.

## Envelope (JSON over Kafka, one record per message)

```json
{
  "schema_version": "1",
  "ts": "2026-12-05T18:00:00.123Z",
  "service": "SYS-DATA-PLATFORM.CNT-SERVING",
  "arch_id": "SYS-DATA-PLATFORM.CNT-SERVING.CMP-RESTAPI",
  "kind": "log",
  "severity": "INFO",
  "body": {"msg": "request served", "route": "/v1/tables", "status": 200},
  "attributes": {"compose.service": "serving", "compose.profile": "core"},
  "trace": {"trace_id": "…", "span_id": "…"},
  "classification": "internal: telemetry",
  "replay_id": null,
  "is_replay": false
}
```

Field rules:

- `arch_id` — the D4 `@arch-id` of the emitting component/container when one
  applies, tying telemetry to the architecture model.
- `kind` — `log | metric | trace | audit`.
- `replay_id` / `is_replay` — always present; `null`/`false` on live records.
- `classification` — free-form D4-style string; the redaction processor must
  guarantee no secrets reach any value.
- One `kind` per topic family; do not mix.

## Iceberg landing tables

| Table | Source topic | Notes |
| :--- | :--- | :--- |
| `obs.logs` | `telemetry.live.logs`, `telemetry.live.audit` | partitioned by day |
| `obs.metrics` | `telemetry.live.metrics` | rollup source |
| `obs.traces` | `telemetry.live.traces` | service-graph source |

Landing is append-only; correction happens via new events, never rewrites.
