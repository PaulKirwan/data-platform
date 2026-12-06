#!/usr/bin/env bash
# Chaos harness drills (CNT-CHAOS.CMP-ROLLER, DEC-DP-009).
# Kills components and verifies the stack recovers — evidence through the
# platform's own health checks. Run from the compose directory.
set -uo pipefail
cd "$(dirname "$0")/../compose"

COMPOSE="docker compose -p data-platform -f docker-compose.yml"
PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }

wait_http() { # url, seconds
  for _ in $(seq 1 "$2"); do curl -fsS "$1" >/dev/null 2>&1 && return 0; sleep 1; done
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
if curl -fsS "http://127.0.0.1:18080/api/2.1/unity-catalog/catalogs/foundation_spike" >/dev/null 2>&1; then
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

echo
echo "chaos: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
