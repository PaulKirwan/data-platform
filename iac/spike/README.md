# Spike — DEC-DP-013 integration gate

Stage 1 verifies the platform's most stateful dependencies before any
application code is written:

1. Unity Catalog OSS serves the Iceberg REST Catalog API.
2. Catalog metadata persists in PostgreSQL (`CNT-UC.CMP-DB`) and survives a
   UC restart (the `data/ucdb/` bind mount is the durable store).
3. Object storage (`CNT-LAKEHOUSE`) is S3-compatible with a `lakehouse` bucket.

Stage 2 (next) adds the Spark/Iceberg client with credential vending.

## Run

```bash
cp .env.example .env          # then fill in the values
docker compose -f iac/spike/docker-compose.yml --project-directory iac/spike up -d
bash iac/spike/verify-stage1.sh
```

## Supply-chain note

MinIO community images were removed from Docker Hub in September 2026
(quay.io refuses anonymous pulls too). The lakehouse therefore runs
`pgsty/silo` — a maintained MinIO fork with the same S3 API, environment
contract, `mc` client and on-disk format. Recorded in `docs/versions.md`.

`ArchID` comments in the compose file carry the D4 traceability for each
component; entities are `planned` until this spike flips them `active`.
