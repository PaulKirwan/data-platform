# Streaming & Ingestion

Kafka (`127.0.0.1:9094` on the host) is the event backbone for trips, alerts and
telemetry. Apicurio Registry on `127.0.0.1:18081` stores and enforces the JSON
Schema contract (`src/alembic_platform/streaming/ingest/trip_event.schema.json`).

## Guides

- [Connect to Kafka](guides/kafka.md) — topics, consumer groups and safe test
  messages.
- [TLC ingestion and Bronze replay](operations/ingestion.md) — pinned download,
  batch staging, stream loading and replay windows.
- [Query cookbook](../compute/guides/cookbook.md) — inspect Bronze/lambda/kappa
  tables after ingestion.

## Operations and verification

- `compose/verify/streaming/verify-registry.sh` verifies the schema registry and
  producer-side contract enforcement.
- `compose/verify/compute/verify-workloads.sh` exercises TLC download, stream
  loading and replay; `compose/verify/serving/verify-apps.sh` covers DLQ and
  event-driven consumers.
- Flink streaming templates live under
  `src/alembic_platform/streaming/flink/`; the Flink kappa comparison is
  documented in the evidence pages.

## Architecture

- [Flink component view](../../architecture/L3-flink.md)
- [Data-plane container view](../../architecture/L2-data.md)
