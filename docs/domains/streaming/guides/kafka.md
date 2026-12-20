# Kafka

Apache Kafka carries the platform's domain events, processed results, alerts
and its own telemetry. DBCode can browse topics, inspect messages, monitor
consumer groups and produce test messages.

## Connect

| Field | Value |
| :--- | :--- |
| DBCode type | Apache Kafka |
| Bootstrap broker | `127.0.0.1:9094` |
| Authentication | No Auth |
| TLS | Off |

!!! note "Why 9094, not 9092"
    The broker advertises `kafka:9092` to in-network clients. That hostname
    does not resolve from your laptop. The compose reference adds a dedicated
    host-facing listener advertised at `127.0.0.1:9094`; internal services keep
    using `kafka:9092`.

## Topics

| Topic | Producer | What it holds |
| :--- | :--- | :--- |
| `trips.raw` | Ingest producer / seed loader | Raw trip events |
| `trips.processed` | Event-driven applications | Processed trip events |
| `trips.dlq` | Ingest path | Malformed or rejected events |
| `alerts` | Monitoring agents, alert bridge | Platform alerts and agent findings |
| `telemetry.live.logs` | OpenTelemetry collector | Live log envelopes |
| `telemetry.live.metrics` | OpenTelemetry collector | Live metric envelopes |
| `telemetry.live.traces` | OpenTelemetry collector | Live trace envelopes |
| `telemetry.live.audit` | OpenTelemetry collector | Live audit envelopes |
| `telemetry.replay.logs` | Telemetry replay engine | Replayed logs, stamped with `replay_id` |

## Browse messages

In DBCode:

1. Connect to the Kafka server.
2. Expand a topic to load its column details and retained-offset span.
3. Open the topic to see the newest messages across partitions.
4. JSON payloads are expanded into columns automatically.

Kafka connections are command-based, not SQL. `TOPICS` and `LIST` both list
topics:

```text
TOPICS
```

SQL statements return an error on a Kafka connection.

## Produce a test message

Use the DBCode data grid to insert a message into a test topic. Do **not**
produce to `trips.raw` during a demonstration unless you intend the pipelines
to consume it; the ingest path and the reconciliation jobs will see it.

Messages are JSON in the platform's trip-event shape. If you are testing a
consumer, prefer a dedicated test topic and clean it up afterwards.

## Schema registry

Producers validate trip events against the Apicurio Registry before publishing.
The registry is at <http://127.0.0.1:18081> (API base
`/apis/registry/v2`), with group `default` and artifact `trip-event`. The
checked-in contract is `src/alembic_platform/streaming/ingest/trip_event.schema.json`; the registry
enforces a `BACKWARD` compatibility rule. Invalid payloads go to `trips.dlq`.

```bash
bash compose/verify/streaming/verify-registry.sh
```

## Retention

Kafka retention is finite and configured per topic. The durable replay log for
the trip domain is the Bronze Iceberg table, not Kafka. The ingest loader's
`--mode replay` re-streams a selected Bronze pickup window onto Kafka; see
[ingestion and Bronze replay](../operations/ingestion.md). See
[DEC-DP-010](../../../decisions.md#dec-dp-010-controlled-lambdakappa-comparison-and-log-retention)
for the hybrid replay design.

## Troubleshooting

- **Metadata error or connection reset** — you are probably connected to
  `127.0.0.1:9092`; switch to `127.0.0.1:9094`.
- **Unknown topic** — the topic list is created by `kafka-init`; wait for the
  compose initialization to finish.
- **No messages** — the ingest or telemetry producer may not be running, or
  the topic's retention window may have passed.
- **Consumer lag looks wrong** — DBCode shows an approximate retained-offset
  span, not an exact message count.
