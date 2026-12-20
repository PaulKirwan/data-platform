# Kyuubi gateway + Gold exports verification (DEC-DP-019)

- date: 2026-12-06
- services: `kyuubi` (compose profile `compute`, :10009), export job, chaos drills

## Verified

| Check | Result |
| :--- | :--- |
| `exports.trips_by_vendor` published as an **external Iceberg** table (PyIceberg, explicit location) | ✓ rows=3, vendors=[1,2,4] |
| Kyuubi 1.9.0 JDBC on Spark 3.5.10 + **iceberg 1.11** | ✓ Spark SQL 3.5.10, iceberg 1.11.0 |
| Kyuubi reads the governed **managed** table `unity.kappa.trips` (vended credentials) | ✓ 749 rows |
| Kyuubi reads the BI export `unity.exports.trips_by_vendor` | ✓ 3 rows |
| Chaos drill extended: lakehouse kill → objects survive; Spark Connect kill → recovers | ✓ 9/9 |

## Findings

1. **Iceberg 1.11 ships a Spark 3.5 runtime** — the old vending limitation was the
   1.7.1 client. Kyuubi therefore serves managed tables, not just externals
   (DEC-DP-019 amendment).
2. **Iceberg 1.11 is compiled for Java 17** — the Kyuubi container runs the
   `apache/spark:3.5.10-java17` image; the python3 image (Java 11) fails with
   `UnsupportedClassVersionError`.
3. **PARQUET external tables are not servable through the Iceberg REST
   surface** — the export had to be an external *Iceberg* table with an
   explicit `location` (PyIceberg `create_table(location=...)`).
4. **Null vendor keys** (from the chaos marker written to `trips.raw`) cannot
   satisfy the export's required key — the publisher filters them (DQ rule).
5. Kyuubi needs writable `work/` and `logs/` dirs on the bind mount (uid 185),
   and the whole Kyuubi tree must be mounted at `/opt/kyuubi` so the work dir
   lands inside the writable tree.

## Reproduction

`compose/verify/serving/verify-apps.sh` includes the exports + Kyuubi steps; `scripts/operations/drill.sh`
covers the lakehouse and Spark Connect drills.

## Semantic execution over Kyuubi (review 020 follow-up)

`POST /metrics/{name}/query` submits the Ossie metric SQL over JDBC to
Kyuubi (`REL-SEMANTIC-KYUUBI-01`), mapping the REST catalog name `platform`
to the Kyuubi catalog `unity` and pinning a real session database (`kappa`,
since the catalog has no `default` schema). Verified:
`revenue` → 34537.25, `trip_count` → 749.

`?engine=spark-thrift` executes the same metric SQL through the
catalog-configured Spark 4.1 Thrift Server (`REL-SEMANTIC-SPARK-01`) with the
read-only serving token; both engines were verified against the same governed
table (see `docs/evidence/smaller-gaps.md`). The Kyuubi `FLINK_SQL` engine is
also available experimentally via a JDBC session property; it uses a shared
Flink 1.19.2 distribution because Kyuubi 1.9 supports Flink 1.16–1.19 while the
kappa cluster remains 1.20.5.
