#!/usr/bin/env bash
# Verify Dagster orchestration: webserver, Docker socket and the export job.
set -uo pipefail
cd "$(dirname "$0")"

PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }

COMPOSE="docker compose -p data-platform -f docker-compose.yml --profile apps --profile compute"
$COMPOSE up -d dagster dagster-daemon serving >/dev/null 2>&1

for _ in $(seq 1 60); do
  curl -fsS http://127.0.0.1:13002/server_info >/dev/null 2>&1 && break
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

echo
echo "orchestration verification: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
