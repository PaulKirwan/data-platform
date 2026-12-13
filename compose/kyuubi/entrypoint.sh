#!/bin/bash
# Render the UC service token into Spark defaults, then start Kyuubi.
set -euo pipefail

: "${UC_TOKEN_FILE:=/tokens/platform.token}"
[ -s "$UC_TOKEN_FILE" ] || {
  echo "missing UC token file: $UC_TOKEN_FILE" >&2
  exit 1
}
TOKEN=$(cat "$UC_TOKEN_FILE")

mkdir -p /tmp/kyuubi-spark-conf
sed \
  -e "s|^spark.sql.catalog.unity.token=.*|spark.sql.catalog.unity.token=$TOKEN|" \
  /opt/kyuubi-conf/spark-defaults.conf > /tmp/kyuubi-spark-conf/spark-defaults.conf

export SPARK_CONF_DIR=/tmp/kyuubi-spark-conf
exec /opt/kyuubi/apache-kyuubi-1.9.0-bin/bin/kyuubi run
