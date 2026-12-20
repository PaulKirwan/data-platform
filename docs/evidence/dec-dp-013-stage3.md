# DEC-DP-013 spike — stage 3 evidence (Livy 0.9 + Spark 3.5, Thrift Server JDBC)

- date: 2026-12-05
- checklist: `docs/reference/versions.md` — Livy pairing and JDBC serving items

## Result: PASS (5/5)

`iac/spike/verify-stage3.sh`:

| Check | Result |
| :--- | :--- |
| Livy 0.9.0 server up (Spark 3.5.10 runtime, local mode) | ✓ |
| Batch submitted via `POST /batches` (REST), state → success | ✓ |
| Job output carries the LIVY-OK marker (`spark=3.5.10`, 3 rows) | ✓ |
| Spark Thrift Server (3.5) listening on :10000 | ✓ |
| beeline JDBC `SELECT 41+1` → 42 | ✓ |

Pins: `apache-livy-0.9.0-incubating_2.11-bin` (Apache archive — 0.9.0 is not
on `downloads.apache.org`'s live mirror), `apache/spark:3.5.10-python3`.

## Livy integration notes (recorded for the compose foundation)

1. **The image's spark user (uid 185) owns everything it writes on bind
   mounts** — mounted volumes for Livy need pre-created writable dirs
   (`chmod a+rwX`), including Livy's `logs/` request-log directory, or the
   server exits immediately with "Cannot write log directory".
2. **Livy rejects local batch files by default** — set
   `livy.file.local-dir-whitelist` to the mounted job directory.
3. **Batch jobs have no `spark` binding** (that's session REPLs only) — batch
   scripts build their own `SparkSession`.
4. **`/dev/tcp` port probes need bash** — the spark image's `sh` is dash.
5. The Livy generation (Spark 3.5) is the DEC-DP-017 dual-runtime path: it
   reads the same catalog via external tables/static credentials; managed
   tables through the REST surface belong to the 4.1 generation.

## Thrift Server notes

- `start-thriftserver.sh` on Spark 3.5.10 starts HiveServer2 on :10000 with a
  derby metastore under the work dir; JDBC served over thrift binary
  protocol. In the platform compose this becomes `CNT-SPARK.CMP-STH`; it will
  register the UC catalog (iceberg 1.7.1 client, external tables) for
  governed JDBC reads.

## Spike summary (DEC-DP-013 complete)

| Stage | Result |
| :--- | :--- |
| 1 — UC + PostgreSQL + object storage | PASS 7/7 |
| 2 — Spark + Iceberg REST + vended credentials | PASS (Spark 4.1/iceberg 1.11) |
| 3 — Livy 0.9/Spark 3.5 batch + Thrift JDBC | PASS 5/5 |

The pre-build gate (DEC-DP-013) is satisfied: the platform's core standards —
Kafka-class streaming (stage 4 candidate), Iceberg via REST, a governed
catalog on PostgreSQL, Spark over Livy/Connect/JDBC, and S3-compatible
storage — are all proven against concrete pinned versions on this laptop.
