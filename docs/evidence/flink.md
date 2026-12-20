# Flink kappa engine verification (DEC-DP-019)

- date: 2026-12-06
- stack: Flink 1.20.5 (session cluster), iceberg-flink-runtime 1.11.0, flink-sql-connector-kafka 3.4.0-1.20

## Verified

| Check | Result |
| :--- | :--- |
| Flink session cluster (JobManager + TaskManager, 2 slots) | ✓ UI :8081 |
| SQL job: bounded read `trips.raw` → `kappa_flink.trips` through UC Iceberg REST | ✓ FINISHED |
| `kappa_flink.trips` rows (read back via Kyuubi JDBC) | ✓ 1046 |
| Three-way reconciliation | ✓ bronze=500, lambda=1050, kappa=749, **flink=1046** (ratios recorded) |

## Findings

1. **iceberg-flink-runtime needs Hadoop classes** — add the shaded
   `hadoop-client-api` + `hadoop-client-runtime` (3.3.6) bundles to
   `/opt/flink/lib`; the runtime jar marks Hadoop as provided.
2. **S3FileIO needs the AWS SDK** — mount `iceberg-aws-bundle-1.11.0.jar`
   alongside the runtime jar.
3. **Flink JSON fails hard on malformed records** — the chaos-drill marker in
   `trips.raw` killed the first job; `json.ignore-parse-errors = true` is the
   DQ policy (Spark's `from_json` silently nulls, Flink does not — worth
   remembering for cross-engine comparisons).
4. Batch/bounded mode (`scan.bounded.mode=latest-offset` + `execution.runtime-mode=batch`)
   makes the job complete deterministically, which is what the reconciliation
   needs; a continuous Kappa deployment would use streaming mode with
   checkpoints on the bind mount.
5. Counts differ across engines by design (offset windows, DQ handling):
   the reconciliation ratios quantify it — the comparison is doing its job.

## Reproduction

`compose/verify/serving/verify-apps.sh` includes the Flink step (submit, wait FINISHED, read
via Kyuubi, three-way reconcile). Template: `src/alembic_platform/streaming/flink/kappa_flink.sql.template`
rendered with credentials at submit time — never committed.

## Experimental Kyuubi Flink SQL front (2026-12-18)

A one-shot `flink-dist-init` service populates a shared `flink-dist` volume
from `flink:1.19.2-scala_2.12-java17`; Kyuubi mounts it at `/opt/flink` and
runs its Flink SQL engine in embedded local mode for sessions requesting
`kyuubi.engine.type=FLINK_SQL`. Kyuubi 1.9's engine rejects Flink 1.20.5
(upstream supports 1.16–1.19), so this experimental front uses 1.19.2 while
the kappa cluster and job remain on 1.20.5. Verified with `SELECT 40+2` -> 42
through Kyuubi beeline; see `docs/evidence/smaller-gaps.md`.
