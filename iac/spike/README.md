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
contract, `mc` client and on-disk format. Recorded in `docs/reference/versions.md`.

## Fetched artifacts (gitignored — fetch before running stages 2/3)

```bash
# Spark/Iceberg clients (stage 2; refs docs/reference/versions.md)
cd iac/spike/jars
curl -fsSLO https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-spark-runtime-4.1_2.13/1.11.0/iceberg-spark-runtime-4.1_2.13-1.11.0.jar
curl -fsSLO https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-aws-bundle/1.11.0/iceberg-aws-bundle-1.11.0.jar
# OpenLineage Spark listener (emits lineage to Marquez; DEC-DP-026)
curl -fsSLO https://repo1.maven.org/maven2/io/openlineage/openlineage-spark_2.13/1.56.0/openlineage-spark_2.13-1.56.0.jar
# optional Spark 3.5/iceberg 1.7.1 pairing (stage 2 negative-path evidence)
curl -fsSLO https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-spark-runtime-3.5_2.12/1.7.1/iceberg-spark-runtime-3.5_2.12-1.7.1.jar
curl -fsSLO https://repo1.maven.org/maven2/org/apache/iceberg/iceberg-aws-bundle/1.7.1/iceberg-aws-bundle-1.7.1.jar

# Livy distribution (stage 3; 0.9.0 lives in the Apache archive only)
cd ../livy
curl -fL -o livy-0.9.0-bin.zip https://archive.apache.org/dist/incubator/livy/0.9.0-incubating/apache-livy-0.9.0-incubating_2.11-bin.zip
unzip -q livy-0.9.0-bin.zip
chmod -R a+rwX apache-livy-0.9.0-incubating_2.11-bin   # container runs as uid 185
```

`ArchID` comments in the compose file carry the D4 traceability for each
component; entities are `planned` until this spike flips them `active`.
