#!/usr/bin/env bash
# Verify Dagster orchestration: webserver, Docker socket and the export job.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"

if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi
DEX_URL=${DEX_URL:-http://127.0.0.1:5556}

PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }
dex_token() {
  curl -fsS -X POST "$DEX_URL/token" \
    -H 'Content-Type: application/x-www-form-urlencoded' \
    -d "grant_type=client_credentials&client_id=$1&client_secret=$2&scope=openid" \
    2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin).get("access_token", ""))' 2>/dev/null
}

COMPOSE="docker compose -p data-platform -f docker-compose.yml --profile apps --profile compute"
$COMPOSE build dagster dagster-daemon >/dev/null 2>&1
$COMPOSE up -d --force-recreate dagster dagster-daemon >/dev/null 2>&1
$COMPOSE up -d serving ontology-api dex >/dev/null 2>&1

for _ in $(seq 1 60); do
  curl -fsS http://127.0.0.1:13002/server_info >/dev/null 2>&1 && break
  sleep 2
done
for _ in $(seq 1 60); do
  curl -fsS http://127.0.0.1:8004/health >/dev/null 2>&1 && break
  sleep 2
done
curl -fsS http://127.0.0.1:13002/server_info 2>/dev/null | grep -q 'dagster_version' \
  && ok "Dagster webserver is healthy" || bad "Dagster webserver is not healthy"

SMOKE=$(docker exec -w /opt/dagster/app data-platform-dagster-1 \
  dagster job execute -f definitions.py -j smoke_job 2>&1)
if printf '%s' "$SMOKE" | grep -q "RUN_SUCCESS"; then
  ok "smoke_job completed through the Docker socket"
else
  bad "smoke_job failed"
  printf '%s\n' "$SMOKE" | tail -5
fi

EXPORT=$(docker exec -w /opt/dagster/app data-platform-dagster-1 \
  dagster job execute -f definitions.py -j export_job 2>&1)
if printf '%s' "$EXPORT" | grep -q "EXPORTS-OK" \
   && printf '%s' "$EXPORT" | grep -q "RUN_SUCCESS"; then
  ok "export_job published exports.trips_by_vendor"
else
  bad "export_job failed"
  printf '%s\n' "$EXPORT" | tail -5
fi

SCHEDULES=$(docker exec -w /opt/dagster/app data-platform-dagster-1 \
  dagster schedule list -f definitions.py 2>&1)
if printf '%s' "$SCHEDULES" | grep -q "daily_platform_schedule"; then
  ok "daily_platform_schedule is registered"
else
  bad "daily_platform_schedule is missing"
fi

ANON_CODE=$(curl -sS -o /dev/null -w '%{http_code}' -X POST \
  http://127.0.0.1:8004/rebuild 2>/dev/null)
[ "$ANON_CODE" = "401" ] \
  && ok "ontology rebuild rejects anonymous requests (401)" \
  || bad "ontology rebuild anonymous status was $ANON_CODE"
VIEWER_TOKEN=$(dex_token svc-serving "${DEX_SERVING_CLIENT_SECRET:-}")
VIEWER_CODE=$(curl -sS -o /dev/null -w '%{http_code}' -X POST \
  -H "Authorization: Bearer ${VIEWER_TOKEN:-}" \
  http://127.0.0.1:8004/rebuild 2>/dev/null)
[ "$VIEWER_CODE" = "403" ] \
  && ok "ontology rebuild rejects viewer token (403)" \
  || bad "ontology rebuild viewer status was $VIEWER_CODE"

ONTOLOGY=$(docker exec -w /opt/dagster/app data-platform-dagster-1 \
  dagster job execute -f definitions.py -j ontology_rebuild_job 2>&1)
if printf '%s' "$ONTOLOGY" | grep -q "ONTOLOGY-OK" \
   && printf '%s' "$ONTOLOGY" | grep -q "RUN_SUCCESS"; then
  ok "ontology_rebuild_job rebuilt the graph via the authenticated API"
else
  bad "ontology_rebuild_job failed"
  printf '%s\n' "$ONTOLOGY" | tail -8
fi

echo
echo "orchestration verification: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
