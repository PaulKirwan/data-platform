# Observability & Operations

Platform telemetry is treated as governed, replayable data:
**OpenTelemetry Collector → Kafka `telemetry.live.*` → Iceberg `obs.*`**,
alongside Prometheus, Grafana dashboards/alerts and infrastructure probes.

## Guides and operations

- [Platform telemetry](guides/telemetry.md) — signal flow, topics, tables,
  dashboards, redaction and verification.
- [Telemetry contract](../../reference/telemetry-schema.md) — envelope and
  topic schema.
- Chaos and recovery: `scripts/operations/drill.sh` runs recovery drills;
  `compose/verify/observability/verify-telemetry.sh` verifies the OTLP path.

## Architecture

- [Telemetry Collection](../../architecture/L3-telemetry.md) ·
  [Telemetry container view](../../architecture/L2-telemetry.md)
