# Platform telemetry

Alembic instruments its Python services, pipelines and infrastructure so
operational telemetry is observable through the same governed data surfaces as
application data.

## Signal path

1. Python services emit OTLP/HTTP logs, metrics, traces and audit records via
   `src/alembic_platform/core/telemetry.py` (or the pipeline telemetry helper).
2. The OpenTelemetry Collector (`127.0.0.1:4318` host endpoint) applies
   redaction, buffers to disk and publishes envelopes to Kafka
   `telemetry.live.{logs,metrics,traces,audit}`.
3. Spark telemetry landing/rollup/replay jobs write governed Iceberg tables
   under `unity.obs.*` (`logs`, `metrics`, `traces`, `audit`, rollup tables).
4. Grafana (`127.0.0.1:13000`) and Prometheus (`127.0.0.1:9090`) surface
   dashboards and alerts; the Grafana alert bridge publishes alerts to Kafka.

The `telemetry-agent` sidecar collects Docker logs, container gauges and
availability probes for infrastructure containers.

## Contract and redaction

The envelope and topic contract is
[`docs/reference/telemetry-schema.md`](../../../reference/telemetry-schema.md).
Never emit credentials, tokens or customer data. Services redact sensitive
fields before export; local placeholders stay in git-ignored environment files.

## Verification

```bash
bash compose/verify/observability/verify-telemetry.sh
```

The script starts a standalone collector, emits one log/metric/trace/audit
record and asserts each reaches its matching Kafka topic. Audit and telemetry
failures must not block core mutations.

## Architecture

- [Telemetry Collection](../../../architecture/L3-telemetry.md)
- [Telemetry container view](../../../architecture/L2-telemetry.md)
