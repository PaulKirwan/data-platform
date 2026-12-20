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

# Keep the Spark defaults and add the experimental Flink engine defaults in a
# writable conf directory (the Kyuubi distribution mount stays read-only for
# config files). Kyuubi 1.9's Flink SQL engine uses an embedded local target
# with the Flink 1.19 distribution mounted at /opt/flink.
mkdir -p /tmp/kyuubi-conf
cp -a /opt/kyuubi/apache-kyuubi-1.9.0-bin/conf/. /tmp/kyuubi-conf/
cat >> /tmp/kyuubi-conf/kyuubi-defaults.conf <<'EOF'

# Experimental Flink SQL engine (REL-KYUUBI-FLINK-01)
flink.execution.target=local
EOF

export SPARK_CONF_DIR=/tmp/kyuubi-spark-conf
export KYUUBI_CONF_DIR=/tmp/kyuubi-conf
exec /opt/kyuubi/apache-kyuubi-1.9.0-bin/bin/kyuubi run
