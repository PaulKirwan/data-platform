#!/usr/bin/env bash
# Chaos harness drills (CNT-CHAOS.CMP-ROLLER, DEC-DP-009).
# Kills components and verifies the stack recovers — evidence through the
# platform's own health checks. Run from the compose directory.
# @arch-rel: REL-CHAOS-METABASE-01
set -uo pipefail
cd "$(dirname "$0")/../compose"

if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

COMPOSE="docker compose -p data-platform -f docker-compose.yml"
UC_ADMIN_TOKEN=$(docker exec data-platform-unitycatalog-1 cat etc/conf/token.txt 2>/dev/null)
AUTH=(-H "Authorization: Bearer $UC_ADMIN_TOKEN")
PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }

wait_http() { # url, seconds
  for _ in $(seq 1 "$2"); do curl -fsS "${AUTH[@]}" "$1" >/dev/null 2>&1 && return 0; sleep 1; done
  return 1
}

echo "== drill 1: kill the catalog (UC), metadata must survive (PostgreSQL)"
$COMPOSE kill unitycatalog >/dev/null 2>&1
sleep 2
if wait_http "http://127.0.0.1:18080/api/2.1/unity-catalog/catalogs" 3; then
  bad "UC answered while killed"
else
  ok "UC is down while killed"
fi
$COMPOSE start unitycatalog >/dev/null 2>&1
if wait_http "http://127.0.0.1:18080/api/2.1/unity-catalog/catalogs" 60; then
  ok "UC recovered after restart"
else
  bad "UC did not recover"
fi
if curl -fsS "${AUTH[@]}" "http://127.0.0.1:18080/api/2.1/unity-catalog/catalogs/foundation_spike" >/dev/null 2>&1; then
  ok "catalog metadata survived the crash (PostgreSQL)"
else
  bad "catalog metadata missing after crash"
fi

echo "== drill 2: kill Kafka while idle, broker must recover"
$COMPOSE kill kafka >/dev/null 2>&1
sleep 2
$COMPOSE start kafka >/dev/null 2>&1
UP=0
for _ in $(seq 1 60); do
  docker exec data-platform-kafka-1 sh -c '/opt/kafka/bin/kafka-broker-api-versions.sh --bootstrap-server localhost:9092 >/dev/null 2>&1' && { UP=1; break; }
  sleep 2
done
[ "$UP" = 1 ] && ok "Kafka broker recovered after kill" || bad "Kafka did not recover"

echo "== drill 3: data survives broker restart (durable streaming)"
if docker exec data-platform-kafka-1 sh -c "printf 'chaos-marker\n' | /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server localhost:9092 --topic trips.raw >/dev/null 2>&1"; then
  ok "produced marker after recovery"
fi
CONSUMED=$(docker exec data-platform-kafka-1 sh -c "/opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic trips.raw --from-beginning --max-messages 1 --timeout-ms 15000 2>/dev/null")
[ "$CONSUMED" = "trip-1" ] && ok "earlier data retained in the log ($CONSUMED)" || bad "unexpected first record: $CONSUMED"

echo "== drill 4: kill the lakehouse, objects must survive (durable files)"
docker exec data-platform-lakehouse-1 sh -c 'true' 2>/dev/null
MARKER="chaos-$(date +%s)"
docker run --rm --network data-platform_default --env-file .env \
  docker.io/pgsty/silo:RELEASE.2026-10-26T00-00-00Z sh -c \
  "mc alias set l http://lakehouse:9000 \"\$LAKEHOUSE_ROOT_USER\" \"\$LAKEHOUSE_ROOT_PASSWORD\" >/dev/null 2>&1 && echo '$MARKER' | mc pipe l/lakehouse/.spike/$MARKER >/dev/null 2>&1" 2>/dev/null
$COMPOSE kill lakehouse >/dev/null 2>&1
sleep 2
$COMPOSE start lakehouse >/dev/null 2>&1
for _ in $(seq 1 40); do curl -fsS http://127.0.0.1:9000/minio/health/live >/dev/null 2>&1 && break; sleep 2; done
SURVIVED=$(docker run --rm --network data-platform_default --env-file .env \
  docker.io/pgsty/silo:RELEASE.2026-10-26T00-00-00Z sh -c \
  "mc alias set l http://lakehouse:9000 \"\$LAKEHOUSE_ROOT_USER\" \"\$LAKEHOUSE_ROOT_PASSWORD\" >/dev/null 2>&1 && mc stat l/lakehouse/.spike/$MARKER >/dev/null 2>&1 && echo YES" 2>/dev/null)
[ "$SURVIVED" = "YES" ] && ok "lakehouse recovered and objects survived" || bad "lakehouse objects lost"

echo "== drill 5: kill Spark Connect, service must come back"
if docker ps -a --format '{{.Names}}' | grep -q data-platform-spark-connect-1; then
  $COMPOSE kill spark-connect >/dev/null 2>&1
  sleep 2
  $COMPOSE start spark-connect >/dev/null 2>&1
  UP=0
  for _ in $(seq 1 60); do
    docker exec data-platform-spark-connect-1 bash -c 'echo > /dev/tcp/127.0.0.1/15002' 2>/dev/null && { UP=1; break; }
    sleep 2
  done
  [ "$UP" = 1 ] && ok "Spark Connect recovered" || bad "Spark Connect did not recover"
else
  ok "Spark Connect not deployed in this profile (skipped)"
fi

echo "== drill 6: kill the telemetry collector (if running)"
if docker ps --format '{{.Names}}' | grep -q otel; then
  $COMPOSE kill otel-collector >/dev/null 2>&1
  sleep 2
  $COMPOSE start otel-collector >/dev/null 2>&1
  sleep 5
  ok "collector restarted"
else
  ok "collector not running in this profile (skipped)"
fi

echo "== drill 7: back up and restore the Metabase application database"
if docker ps --format '{{.Names}}' | grep -q data-platform-metabase-db-1; then
  DUMP=$(mktemp)
  SCRATCH=metabase_restore_check
  if $COMPOSE exec -T metabase-db pg_dump -U "${METABASE_DB_USER:-metabase}" \
       -d "${METABASE_DB_NAME:-metabase}" -Fc > "$DUMP" 2>/dev/null; then
    ok "Metabase app database dumped ($(stat -c '%s' "$DUMP") bytes)"
    $COMPOSE exec -T metabase-db psql -U "${METABASE_DB_USER:-metabase}" -d postgres \
      -c "DROP DATABASE IF EXISTS $SCRATCH WITH (FORCE);" >/dev/null 2>&1
    $COMPOSE exec -T metabase-db psql -U "${METABASE_DB_USER:-metabase}" -d postgres \
      -c "CREATE DATABASE $SCRATCH;" >/dev/null 2>&1
    if $COMPOSE exec -T metabase-db pg_restore -U "${METABASE_DB_USER:-metabase}" \
         -d "$SCRATCH" --no-owner --no-privileges < "$DUMP" >/dev/null 2>&1; then
      DASHBOARDS=$($COMPOSE exec -T metabase-db psql -U "${METABASE_DB_USER:-metabase}" \
        -d "$SCRATCH" -tAc "SELECT count(*) FROM report_dashboard WHERE name='TLC Trip Analytics';" \
        2>/dev/null | tr -d '[:space:]')
      [ "$DASHBOARDS" = "1" ] \
        && ok "restored dump contains the TLC dashboard" \
        || bad "restored dump is missing the TLC dashboard"
    else
      bad "Metabase app database restore failed"
    fi
    $COMPOSE exec -T metabase-db psql -U "${METABASE_DB_USER:-metabase}" -d postgres \
      -c "DROP DATABASE IF EXISTS $SCRATCH WITH (FORCE);" >/dev/null 2>&1
  else
    bad "Metabase app database dump failed"
  fi
  rm -f "$DUMP"
else
  ok "Metabase app DB not running in this profile (skipped)"
fi

echo
echo "chaos: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
