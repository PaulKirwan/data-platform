# DEC-DP-013 spike — stage 1 evidence (UC + PostgreSQL + object storage)

- date: 2026-12-05
- commit: 16c2f72… (spike scaffold) → this commit (results)
- checklist: `docs/reference/versions.md` "Known integration risks"

## Result: PASS (7/7)

`iac/spike/verify-stage1.sh`:

| Check | Result |
| :--- | :--- |
| UC REST API live (`GET /catalogs`) | ✓ |
| Create catalog with `storage_root` (S3) via REST | ✓ |
| Create schema via REST | ✓ |
| Create external table via REST (columns incl. `position` + `type_json`) | ✓ |
| Catalog persists in PostgreSQL across a UC restart | ✓ |
| Table persists in PostgreSQL across a UC restart | ✓ |
| S3 write+read round-trip on bucket `lakehouse` (Silo) | ✓ |

Stack: `unitycatalog/unitycatalog:latest` (v0.7.0, digest
`sha256:cdacdc5e7624795e7b2a18ece0d7357c5a1ec640db17fccb4d0fb208dd0d335b`,
image built 2026-10-13) + `postgres:16.9` + `pgsty/silo:RELEASE.2026-10-26T00-00-00Z`.

## UC integration notes discovered (recorded for stage 2 and versions.md)

1. **PostgreSQL is not on the classpath.** The image ships the Postgres
   driver in its coursier cache but the read-only `target/classpath` excludes
   it; the compose file mounts a generated classpath file. Must be upstreamed
   or vendored into the image for a real deployment.
2. **Image config rendering.** The image has no `envsubst`; properties are
   rendered with heredocs in the compose command. Config surface confirmed:
   `etc/conf/server.properties` (S3 per-bucket creds, authorization flags) and
   `etc/conf/hibernate.properties` (DB). Default DB is H2 — PostgreSQL is a
   full override.
3. **Identity conventions.** Entity lookups use a single dotted `full_name`
   path parameter (`/tables/{full_name}`), not slash-separated names — the
   verify script initially used the wrong shape.
4. **Column REST shape.** `POST /tables` requires per-column `position` and a
   `type_json` of the form
   `{"name","type" (string),"nullable","metadata"}`.
5. **S3 endpoint.** The legacy `s3.*` server.properties have no
   custom-endpoint key; MinIO/Silo connectivity relies on the AWS SDK env
   `AWS_ENDPOINT_URL_S3`. Works for external tables (stage 1).
6. **Delta staging routes do not respond in this build.** The documented
   `POST /delta/v1/catalogs/{catalog}/schemas/{schema}/staging-tables`
   (delta.yaml) returns Armeria 404, as do other multi-path-param delta
   routes, while literal-path delta routes (`/delta/v1/config`) and the
   single-param credentials route respond. Consequence: the MANAGED-table
   staging flow (and therefore credential vending, the unitycatalog#844
   risk) must be exercised through the real Spark/Delta client in stage 2 —
   if that also fails, the fallback is external tables + static credentials
   for the reference phase, with credential vending as the upgrade path.

## Stage 2 (next)

Spark 3.5.x + Iceberg runtime + UC REST catalog: write a managed table with
vended credentials, read it back, verify data files in Silo.
