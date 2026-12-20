# Foundation verification — compose stack evidence (DEC-DP-013 closure)

- date: 2026-12-05
- command: `bash compose/verify/storage/verify-foundation.sh`
- stack: `compose/docker-compose.yml` (project `data-platform`)

## Result: PASS (7/7)

| Check | Result |
| :--- | :--- |
| UC REST API live (PostgreSQL metastore) | ✓ |
| Catalog created via REST | ✓ |
| Catalog survives a UC restart (PostgreSQL persistence) | ✓ |
| S3 write+read on the lakehouse bucket (Silo) | ✓ |
| Kafka produce to `trips.raw` | ✓ |
| Kafka consume from `trips.raw` | ✓ |
| Spark 4.1 → UC Iceberg REST → vended credentials → create/insert/delete/read | ✓ |

This closes spike stage 4 (Kafka streaming round-trip: topic lifecycle,
produce, consume) and re-verifies stages 1–2 against the **production compose**
rather than the spike sandbox.

## What the stack runs (core foundation)

| Service | Pin | Durable state |
| :--- | :--- | :--- |
| lakehouse (Silo) | `pgsty/silo:RELEASE.2026-10-26T00-00-00Z` | `data/lakehouse/` |
| ucdb (PostgreSQL) | `postgres:16.9` | `data/ucdb/` |
| unitycatalog | `unitycatalog/unitycatalog:latest` (0.7.0) | ucdb + lakehouse |
| kafka | `apache/kafka:3.9.0` (KRaft) | `data/kafka/` |

Topics created at startup: `trips.raw`, `trips.dlq`, `alerts`,
`telemetry.live.{logs,metrics,traces,audit}` (docs/reference/telemetry-schema.md).

## Deployment requirements discovered by the spike (baked in)

1. UC classpath mount (`compose/init/catalog/uc/classpath`) — the image's read-only
   classpath excludes the PostgreSQL driver.
2. UC entrypoint (`compose/init/catalog/uc/entrypoint.sh`) renders hibernate/server
   properties, compiles the `MinIOStaticCredentialGenerator` extension, and
   supplies the non-empty dummies UC's empty-value-dropping property loader
   requires.
3. `MINIO_DOMAIN` + the `lakehouse.lakehouse` network alias unify virtual-host
   and path-style S3 addressing.
4. `AWS_ENDPOINT_URL_S3`/`AWS_ENDPOINT_URL` env for server-side FileIO.
5. Bind-mount dirs must exist and be writable by container users before first
   start (Kafka runs as uid 1000; the spark image as uid 185).
6. Kafka KRaft env follows the image's documented shape (`://:port`
   listeners, `1@localhost:9093` quorum voters).

## Next (build phase, beyond the spike gate)

Application workloads per the model: ingestion/TLC seed loader, lambda and
kappa pipelines, telemetry collector → Kafka, serving API, semantic/Ossie
models, ontology builder, agents, Dagster orchestration, Grafana, chaos
harness drills, and the planned→active annotation flip (D4 statuses) as each
component's tests land.
