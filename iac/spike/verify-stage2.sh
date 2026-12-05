#!/usr/bin/env bash
# Spike stage 2 — Spark + Iceberg REST against Unity Catalog (DEC-DP-013).
# Creates a fresh catalog, runs the Spark round-trip, asserts STAGE2-OK.
# Usage: bash verify-stage2.sh [spark-version]   (default: 4.1)
set -uo pipefail

cd "$(dirname "$0")"
set -a; source ./.env; set +a
SPARK_VER="${1:-4.1}"

case "$SPARK_VER" in
  4.1)
    IMAGE="apache/spark:4.1.4-python3"
    RUNTIME="/opt/jars/iceberg-spark-runtime-4.1_2.13-1.11.0.jar"
    BUNDLE="/opt/jars/iceberg-aws-bundle-1.11.0.jar"
    ;;
  3.5)
    IMAGE="apache/spark:3.5.10-python3"
    RUNTIME="/opt/jars/iceberg-spark-runtime-3.5_2.12-1.7.1.jar"
    BUNDLE="/opt/jars/iceberg-aws-bundle-1.7.1.jar"
    ;;
  *) echo "unknown spark version $SPARK_VER"; exit 2;;
esac

CAT="stage2_$(date +%s)"
CREATED=$(curl -fsS -X POST "http://127.0.0.1:8080/api/2.1/unity-catalog/catalogs" \
  -H 'Content-Type: application/json' \
  -d "{\"name\": \"$CAT\", \"storage_root\": \"s3://${LAKEHOUSE_BUCKET}/spike/$CAT\"}")
echo "$CREATED" | grep -q '"name"' || { echo "catalog create failed: $CREATED"; exit 1; }
echo "catalog=$CAT"

docker run --rm --network spike_default \
  -v "$PWD/jars:/opt/jars:ro" -v "$PWD/stage2:/opt/stage2:ro" \
  -e UC_CATALOG="$CAT" \
  "$IMAGE" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$RUNTIME,$BUNDLE" \
  /opt/stage2/stage2.py > /tmp/opencode/stage2-run.log 2>&1

if grep -q "STAGE2-OK" /tmp/opencode/stage2-run.log; then
  echo "STAGE2 PASS ($SPARK_VER)"
  grep "STAGE2" /tmp/opencode/stage2-run.log | head -8
  exit 0
else
  echo "STAGE2 FAIL ($SPARK_VER)"
  grep -E "STAGE2|Caused by|ServiceFailure|Forbidden|does not exist|Target host" \
    /tmp/opencode/stage2-run.log | head -8
  exit 1
fi
