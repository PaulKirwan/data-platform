#!/bin/bash
# Start Spark Connect with the UC service token from the token-initializer.
set -euo pipefail

: "${UC_TOKEN_FILE:=/tokens/platform.token}"
[ -s "$UC_TOKEN_FILE" ] || {
  echo "missing UC token file: $UC_TOKEN_FILE" >&2
  exit 1
}
TOKEN=$(cat "$UC_TOKEN_FILE")
OPENLINEAGE_URL="${OPENLINEAGE_URL:-http://marquez:5000}"
OPENLINEAGE_NAMESPACE="${OPENLINEAGE_NAMESPACE:-data-platform}"
OPENLINEAGE_JAR="/opt/jars/openlineage-spark_2.13-1.56.0.jar"
LINEAGE_CONF=()
LINEAGE_JARS=""
if [ -f "$OPENLINEAGE_JAR" ]; then
  LINEAGE_CONF=(
    --conf spark.extraListeners=io.openlineage.spark.agent.OpenLineageSparkListener
    --conf spark.openlineage.transport.type=http
    --conf spark.openlineage.transport.url="$OPENLINEAGE_URL"
    --conf spark.openlineage.namespace="$OPENLINEAGE_NAMESPACE"
  )
  LINEAGE_JARS=",$OPENLINEAGE_JAR"
fi

/opt/spark/sbin/start-connect-server.sh --master 'local[*]' \
  --conf spark.sql.catalog.unity=org.apache.iceberg.spark.SparkCatalog \
  --conf spark.sql.catalog.unity.type=rest \
  --conf spark.sql.catalog.unity.uri=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  --conf spark.sql.catalog.unity.warehouse=platform \
  --conf spark.sql.catalog.unity.token="$TOKEN" \
  --conf spark.sql.catalog.unity.s3.endpoint=http://lakehouse:9000 \
  --conf spark.sql.catalog.unity.s3.path-style-access=true \
  --conf spark.sql.catalog.unity.credentials.uri=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  --conf spark.sql.defaultCatalog=unity \
  "${LINEAGE_CONF[@]}" \
  --jars "/opt/jars/iceberg-spark-runtime-4.1_2.13-1.11.0.jar,/opt/jars/iceberg-aws-bundle-1.11.0.jar${LINEAGE_JARS}"

exec sleep infinity
