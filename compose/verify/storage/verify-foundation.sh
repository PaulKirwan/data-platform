#!/usr/bin/env bash
# Foundation verification — the storage/catalog/streaming spine in one command.
# Verifies (DEC-DP-013 evidence extended to the production compose):
#   1. UC REST API live on PostgreSQL
#   2. Catalog metadata persists across UC restart
#   3. S3 write+read on the lakehouse bucket
#   4. Kafka round-trip on the trips.raw topic
#   5. Spark 4.1 + Iceberg REST write/read through UC with vended credentials
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"
TOKEN_MOUNT="-v $ROOT/data/uc-tokens:/tokens:ro"
TOKEN_ENV="-e UC_TOKEN_FILE=/tokens/platform.token -e PYTHONPATH=/app/src"

COMPOSE="docker compose -p data-platform -f docker-compose.yml"
BASE="http://127.0.0.1:18080/api/2.1/unity-catalog"
PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }
step(){ echo "== $1"; }

[ -f .env ] || { echo "compose/.env missing — copy .env.example"; exit 2; }
set -a; source ./.env; set +a

# Bind-mount sources must exist and be writable by the container users
# (Kafka runs as uid 1000, DEC-DP-009 durable-state inventory).
mkdir -p ../data/lakehouse ../data/kafka ../data/ucdb
chmod 777 ../data/kafka ../data/lakehouse 2>/dev/null || true

step "bring the stack up"
$COMPOSE up -d >/dev/null 2>&1 || { echo "compose up failed"; exit 1; }
UC_ADMIN_TOKEN=""
for _ in $(seq 1 60); do
  UC_ADMIN_TOKEN=$(docker exec data-platform-unitycatalog-1 cat etc/conf/token.txt 2>/dev/null)
  AUTH=(-H "Authorization: Bearer $UC_ADMIN_TOKEN")
  curl -fsS "${AUTH[@]}" "$BASE/catalogs" >/dev/null 2>&1 && break; sleep 2
done
curl -fsS "${AUTH[@]}" "$BASE/catalogs" >/dev/null 2>&1 && ok "UC REST API live" || bad "UC not reachable"

step "catalog round-trip + persistence"
CAT="foundation_spike"
curl -fsS -X POST "$BASE/catalogs" "${AUTH[@]}" -H 'Content-Type: application/json' \
  -d "{\"name\": \"$CAT\", \"storage_root\": \"s3://${LAKEHOUSE_BUCKET}/spike/$CAT\"}" \
  >/dev/null 2>&1 || true
PLATFORM_SUB=$(cat ../data/uc-tokens/platform.token | python3 -c 'import base64,json,sys; t=sys.stdin.read().strip(); p=t.split(".")[1]; p+="="*(-len(p)%4); print(json.loads(base64.urlsafe_b64decode(p))["sub"])')
for privilege in 'USE CATALOG' 'CREATE SCHEMA' 'SELECT' 'MODIFY'; do
  docker exec data-platform-unitycatalog-1 sh -c \
    "TOKEN=\"$UC_ADMIN_TOKEN\"; bin/uc --auth_token \"\$TOKEN\" permission create --securable_type catalog --name '$CAT' --principal '$PLATFORM_SUB' --privilege '$privilege'" >/dev/null 2>&1 || true
done
curl -fsS "${AUTH[@]}" "$BASE/catalogs/$CAT" >/dev/null 2>&1 && ok "catalog $CAT present" || bad "catalog missing"
$COMPOSE restart unitycatalog >/dev/null 2>&1
for _ in $(seq 1 40); do curl -fsS "${AUTH[@]}" "$BASE/catalogs" >/dev/null 2>&1 && break; sleep 2; done
curl -fsS "${AUTH[@]}" "$BASE/catalogs/$CAT" >/dev/null 2>&1 && ok "catalog survives UC restart (PostgreSQL)" || bad "catalog lost after restart"

step "S3 write+read (lakehouse)"
if docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default --env-file .env \
  docker.io/pgsty/silo:RELEASE.2026-10-26T00-00-00Z \
  sh -c 'mc alias set chk http://lakehouse:9000 "$LAKEHOUSE_ROOT_USER" "$LAKEHOUSE_ROOT_PASSWORD" >/dev/null 2>&1 &&
         echo foundation-marker | mc pipe "chk/$LAKEHOUSE_BUCKET/.spike/marker" >/dev/null 2>&1 &&
         mc stat "chk/$LAKEHOUSE_BUCKET/.spike/marker" >/dev/null 2>&1 && echo OK' 2>&1 | grep -q OK; then
  ok "S3 write+read round-trip"
else
  bad "S3 round-trip failed"
fi

step "Kafka round-trip (trips.raw)"
TOKEN="foundation-$(date +%s)"
if docker exec data-platform-kafka-1 sh -c "printf 'trip-1\n' | /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server localhost:9092 --topic trips.raw >/dev/null 2>&1"; then
  ok "produced to trips.raw"
else
  bad "produce failed"
fi
CONSUMED=$(docker exec data-platform-kafka-1 sh -c "/opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic trips.raw --from-beginning --max-messages 1 --timeout-ms 15000 2>/dev/null")
if [ "$CONSUMED" = "trip-1" ]; then ok "consumed from trips.raw: $CONSUMED"; else bad "consume failed: $CONSUMED"; fi

step "Spark 4.1 + Iceberg REST through UC (managed table, vended creds)"
SJ="$(cd .. && pwd)/iac/spike"
if docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$SJ/jars:/opt/jars:ro" -v "$SJ/stage2:/opt/stage2:ro" \
  -e UC_CATALOG="$CAT" \
  apache/spark:4.1.4-python3 /opt/spark/bin/spark-submit --master "local[*]" \
  --jars /opt/jars/iceberg-spark-runtime-4.1_2.13-1.11.0.jar,/opt/jars/iceberg-aws-bundle-1.11.0.jar \
  /opt/stage2/stage2.py > /tmp/data-platform-foundation-spark.log 2>&1 &&
  grep -q "STAGE2-OK" /tmp/data-platform-foundation-spark.log; then
  ok "Spark create/insert/delete/read with vended credentials"
else
  bad "Spark round-trip failed (log: /tmp/data-platform-foundation-spark.log)"
  grep -E "STAGE2|Caused by|Exception" /tmp/data-platform-foundation-spark.log | head -4
fi

echo
echo "foundation: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
