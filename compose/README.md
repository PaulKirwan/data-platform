# Data Platform — compose foundation

The core spine: object storage (Silo/MinIO fork), PostgreSQL, Unity Catalog
(Iceberg REST), Kafka. One command verifies the whole path including a Spark
4.1 → UC → vended-credentials → write/read round-trip.

## Quick start

```bash
cd compose
cp .env.example .env                    # local credentials, git-ignored
# fetch the Spark/Iceberg client jars first (see iac/spike/README.md):
#   iac/spike/jars/iceberg-spark-runtime-4.1_2.13-1.11.0.jar
#   iac/spike/jars/iceberg-aws-bundle-1.11.0.jar
bash verify-foundation.sh              # up + full spine verification
```

Services and ports (loopback only): lakehouse :9000/:9001, UC :8080,
PostgreSQL :5432, Kafka :9092.

Durable state lives in the repo-top-level `data/` tree (`lakehouse/`,
`ucdb/`, `kafka/`) per DEC-DP-009. It is git-ignored.

## Verification

`verify-foundation.sh` asserts:

1. UC REST API live on PostgreSQL
2. Catalog metadata survives a UC restart
3. S3 write+read on the lakehouse bucket
4. Kafka produce/consume round-trip (`trips.raw`)
5. Spark 4.1 + Iceberg REST managed-table round-trip with vended credentials

Evidence: `docs/spikes/foundation-verification.md`.

## Workloads (application layer)

```bash
bash verify-workloads.sh   # requires the foundation up + fetched jars
```

Covers: TLC seed loader (batch + stream), Bronze batch load, Kappa streaming
into Iceberg, serving API (PyIceberg over UC REST), Ossie semantic API +
validator, ontology build, monitoring agents, OTel collector -> Kafka, and
the chaos drill. Evidence: `docs/spikes/workload-verification.md`.

## Notes

- The UC container needs `uc/classpath` (PostgreSQL driver) and the
  `uc/extensions` credential generator — spike findings, see the entrypoint
  comments and `docs/spikes/dec-dp-013-stage2.md`.
- `MINIO_DOMAIN` + the `lakehouse.lakehouse` alias unify S3 addressing styles
  for the UC server's SDK.
- When the application workloads land (pipelines, serving, agents), the D4
  sidecar statuses flip `planned` → `active` with their annotations/tests.
