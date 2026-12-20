#!/usr/bin/env bash
# Verify the DBCode connection paths end to end from the host.
# DBCode itself is a GUI extension; this exercises the same host ports,
# drivers and authentication modes with native clients.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"

if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }
step(){ echo "== $1"; }

SPARK_CLIENT="docker run --rm --network host apache/spark:3.5.10-java17"
KAFKA_CLIENT="docker run --rm --network host apache/kafka:3.9.0"

step "Kyuubi on 127.0.0.1:10009"
KYUUBI_OUT=$($SPARK_CLIENT /opt/spark/bin/beeline \
  -u "jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=PLAIN" \
  --outputformat=tsv2 -e "SELECT COUNT(*) FROM unity.lambda.trips;" 2>&1)
if printf '%s\n' "$KYUUBI_OUT" | grep -Eq '^[[:space:]]*[1-9][0-9]*[[:space:]]*$'; then
  ok "SASL/PLAIN query returns trips"
else
  bad "Kyuubi SASL/PLAIN query failed"
fi
NOSASL_OUT=$($SPARK_CLIENT /opt/spark/bin/beeline \
  -u "jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=noSasl" \
  -e "SELECT 1;" 2>&1)
if printf '%s\n' "$NOSASL_OUT" | grep -q "Could not open client transport"; then
  ok "NOSASL is rejected (use Plain)"
else
  bad "NOSASL unexpectedly connected"
fi

step "UC PostgreSQL on 127.0.0.1:5432"
UCDB_OUT=$(docker run --rm --network host -e PGPASSWORD="${UCDB_PASSWORD:-}" postgres:16.9 \
  psql -h 127.0.0.1 -p 5432 -U "${UCDB_USER:-uc}" -d "${UCDB_NAME:-unitycatalog}" -tAc \
  "SET default_transaction_read_only=on; SELECT count(*) FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog','information_schema');" 2>&1)
if printf '%s\n' "$UCDB_OUT" | grep -Eq '^[[:space:]]*[1-9][0-9]*[[:space:]]*$'; then
  ok "read-only session lists metadata tables"
else
  bad "UC PostgreSQL read-only query failed"
fi

step "Kafka on 127.0.0.1:9094"
KAFKA_TOPICS=$($KAFKA_CLIENT /opt/kafka/bin/kafka-topics.sh \
  --bootstrap-server 127.0.0.1:9094 --list 2>/dev/null)
if printf '%s\n' "$KAFKA_TOPICS" | grep -qx "trips.raw"; then
  ok "host listener lists trips.raw"
else
  bad "Kafka host listener did not list trips.raw"
fi

step "Parquet export download"
PARQUET_OUT=$(bash ./download-parquet.sh 2>&1)
if printf '%s\n' "$PARQUET_OUT" | grep -q "PARQUET-OK"; then
  ok "$(printf '%s\n' "$PARQUET_OUT" | grep 'PARQUET-OK' | sed 's/^PARQUET-OK /downloaded /')"
else
  bad "Parquet download failed"
  printf '%s\n' "$PARQUET_OUT" | tail -3
fi

echo
echo "dbcode verification: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
