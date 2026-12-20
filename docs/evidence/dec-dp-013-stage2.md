# DEC-DP-013 spike — stage 2 evidence (Spark + Iceberg REST + credential vending)

- date: 2026-12-05
- checklist: `docs/reference/versions.md` "Known integration risks" items 2 and 3-adjacent

## Result: PASS (on Spark 4.1 / iceberg 1.11)

`iac/spike/verify-stage2.sh 4.1` — full round-trip through the open-standard
path (UC 0.7.0's Iceberg REST Catalog surface, no UC Spark connector):

| Step | Result |
| :--- | :--- |
| Spark 4.1.4 session with REST catalog (`/api/2.1/unity-catalog/iceberg`) | ✓ |
| `CREATE NAMESPACE` (UC schema via REST) | ✓ |
| `CREATE TABLE` — server-side metadata written to Silo | ✓ |
| `INSERT` 3 rows — **vended credentials used for data files** | ✓ |
| `DELETE` + row counts verified (3 → 2) | ✓ |
| Read-back values correct (`[(1, 8.0), (1, 12.5)]`) | ✓ |
| Parquet data files + Iceberg metadata/manifests verified in Silo | ✓ |

Pins: `apache/spark:4.1.4-python3`, `iceberg-spark-runtime-4.1_2.13:1.11.0`,
`iceberg-aws-bundle:1.11.0`.

## Checklist item 2 verdict: credential vending WORKS

unitycatalog#844 (vending against local MinIO-class stores) is resolved for
the Iceberg REST path in 0.7.0, **given the correct client version** and the
server-side workarounds below. Catalog-managed (staging/vend) Delta flow was
not exercised (delta staging routes 404 in this build — see stage 1 notes);
external + Iceberg tables via REST cover the reference implementation's core
write/read path.

## Findings that shaped the platform (see DEC-DP-017)

1. **Spark 3.5 + iceberg 1.7.1 cannot drive UC 0.7.0's REST surface**: UC
   returns a *relative* `credentials.uri` for per-table credential refresh;
   iceberg 1.7.1's `VendedCredentialsProvider` requires an absolute one
   (`Target host is not specified`). Verified by bytecode inspection: the
   provider does `HTTPClient.builder(props).uri(props.get("credentials.uri"))`
   with no resolution. Iceberg 1.11 clients work. Consequence: dual-generation
   Spark (Livy on 3.5; Connect/REST on 4.1) — DEC-DP-017.
2. **Server-side S3 addressing is virtual-host style** (`lakehouse.lakehouse`)
   even for path-style endpoints; fixed with `MINIO_DOMAIN=lakehouse` on Silo
   (verified: metadata + data files land in the real bucket).
3. **Server-side FileIO has no S3 endpoint config**: the UC server's own
   writes reach the store only via the AWS SDK `AWS_ENDPOINT_URL_S3`/`AWS_ENDPOINT_URL`
   environment. Recorded as a deployment requirement for the compose stack.
4. **Per-bucket S3 config quirk**: empty property values are dropped by UC's
   property loader, which empties the per-bucket credential map; unused
   `s3.awsRoleArn.N` / `s3.sessionToken.N` fields need non-empty dummies, and
   a `s3.credentialGenerator.N` extension (`MinIOStaticCredentialGenerator`,
   vendored at `iac/spike/uc-extensions/`) vends MinIO credentials without a
   session token.
5. **Per-table vended creds carry no session token** (our generator) — the
   client-side refresh flow (iceberg 1.11) renews them via the
   `rest.credentials-endpoint` each table exposes.

## Stage 3 (next)

Livy 0.9.0 + Spark 3.5: submit a batch job through the Livy REST path against
the same catalog (Iceberg 1.7.1 read path / external tables), plus the
Thrift Server JDBC check — then the compose foundation.
