#!/usr/bin/env bash
# Spike stage 3 — DEC-DP-013:
#   a) Livy 0.9.0 + Spark 3.5 batch round-trip through the REST API
#   b) Spark Thrift Server (3.5) JDBC check
set -uo pipefail
cd "$(dirname "$0")"

PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }

SPARK_IMAGE="apache/spark:3.5.10-python3"
LIVY_HOME="/opt/livy/apache-livy-0.9.0-incubating_2.11-bin"

echo "== stage 3a: Livy batch round-trip"
docker rm -f spike-livy >/dev/null 2>&1
docker run -d --name spike-livy --network spike_default \
  -v "$PWD/livy:/opt/livy" -v "$PWD/stage3:/opt/stage3:ro" \
  -e SPARK_HOME=/opt/spark -e LIVY_CONF_DIR=/opt/livy/conf \
  -p 127.0.0.1:8998:8998 \
  "$SPARK_IMAGE" \
  /bin/sh -c "$LIVY_HOME/bin/livy-server" >/dev/null 2>&1

UP=0
for _ in $(seq 1 45); do
  if curl -fsS http://127.0.0.1:8998/batches >/dev/null 2>&1; then UP=1; break; fi
  sleep 2
done
if [ "$UP" = 1 ]; then ok "Livy server up on :8998"; else bad "Livy server did not come up"; fi

if [ "$UP" = 1 ]; then
  BATCH=$(curl -fsS -X POST http://127.0.0.1:8998/batches \
    -H 'Content-Type: application/json' \
    -d '{"file": "/opt/stage3/livy_batch.py"}')
  ID=$(echo "$BATCH" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])" 2>/dev/null)
  STATE=""
  for _ in $(seq 1 60); do
    STATE=$(curl -fsS "http://127.0.0.1:8998/batches/$ID" 2>/dev/null \
      | python3 -c "import json,sys; print(json.load(sys.stdin)['state'])" 2>/dev/null)
    case "$STATE" in success|dead|error) break;; esac
    sleep 2
  done
  if [ "$STATE" = success ]; then
    ok "batch $ID succeeded via Livy REST -> Spark 3.5"
    if curl -fsS "http://127.0.0.1:8998/batches/$ID/log" 2>/dev/null | grep -q "LIVY-OK"; then
      ok "job output carries the LIVY-OK marker"
    else
      bad "LIVY-OK marker not found in batch log"
    fi
  else
    bad "batch $ID ended in state: ${STATE:-none}"
  fi
fi

echo "== stage 3b: Spark Thrift Server JDBC check"
docker rm -f spike-sts >/dev/null 2>&1
docker run -d --name spike-sts --network spike_default \
  -v "$PWD/stage3:/opt/stage3:ro" \
  "$SPARK_IMAGE" \
  /bin/sh -c "/opt/spark/sbin/start-thriftserver.sh --name spike-sts --master 'local[*]' \
    --hiveconf hive.server2.thrift.port=10000 --hiveconf hive.server2.thrift.bind.host=0.0.0.0 \
    --conf spark.sql.warehouse.dir=/tmp/warehouse && sleep infinity" >/dev/null 2>&1

UP=0
for _ in $(seq 1 60); do
  if docker exec spike-sts bash -c 'echo > /dev/tcp/127.0.0.1/10000' 2>/dev/null; then UP=1; break; fi
  sleep 2
done
if [ "$UP" = 1 ]; then
  ok "Thrift Server listening on :10000"
  RESULT=$(docker exec spike-sts /opt/spark/bin/beeline -u "jdbc:hive2://127.0.0.1:10000" \
    -n spike -e "SELECT 41 + 1 AS answer;" 2>/dev/null | grep -E "^\| (42|answer)" | head -2)
  if echo "$RESULT" | grep -q "42"; then
    ok "beeline JDBC query returned 42"
  else
    bad "beeline query failed: $RESULT"
  fi
else
  bad "Thrift Server did not start"
  docker logs spike-sts 2>&1 | tail -5
fi

docker rm -f spike-livy spike-sts >/dev/null 2>&1
echo
echo "stage 3: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
