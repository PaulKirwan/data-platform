#!/usr/bin/env bash
# Verify Cube Core + Metabase end to end.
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

COMPOSE="docker compose -p data-platform -f docker-compose.yml --profile apps --profile compute"
CUBE_URL="http://127.0.0.1:14000"
TRINO_URL="http://127.0.0.1:8085"
METABASE_URL="http://127.0.0.1:13001"
CUBE_SQL_USER=${CUBE_SQL_USER:-cube}
CUBE_SQL_PASSWORD=${CUBE_SQL_PASSWORD:-change-me-cube-sql}
ADMIN_EMAIL=${METABASE_ADMIN_EMAIL:-admin@data-platform.local}
ADMIN_PASSWORD=${METABASE_ADMIN_PASSWORD:-DataPlatform!2026}

step "start Cube and Metabase"
$COMPOSE up -d metabase >/dev/null 2>&1 || bad "services failed to start"

for _ in $(seq 1 90); do
  curl -fsS "$TRINO_URL/v1/info" >/dev/null 2>&1 && break
  sleep 2
done
for _ in $(seq 1 90); do
  curl -fsS "$CUBE_URL/livez" >/dev/null 2>&1 && break
  sleep 2
done
for _ in $(seq 1 90); do
  curl -fsS "$METABASE_URL/api/health" >/dev/null 2>&1 && break
  sleep 2
done

curl -fsS "$TRINO_URL/v1/info" >/dev/null 2>&1 \
  && ok "Trino coordinator is healthy" || bad "Trino coordinator is not healthy"
TRINO_ROWS=$(python3 - <<'PY' 2>/dev/null
import json, urllib.request

url = "http://127.0.0.1:8085/v1/statement"
req = urllib.request.Request(
    url,
    data=b"SELECT count(*) FROM iceberg.lambda.trips",
    headers={
        "X-Trino-User": "verify",
        "X-Trino-Catalog": "iceberg",
        "X-Trino-Schema": "lambda",
        "Content-Type": "text/plain",
    },
    method="POST",
)
data = json.load(urllib.request.urlopen(req, timeout=60))
rows = []
while True:
    rows.extend(data.get("data", []))
    if not data.get("nextUri"):
        break
    data = json.load(urllib.request.urlopen(data["nextUri"], timeout=60))
print(rows[0][0] if rows else 0)
PY
)
[ "${TRINO_ROWS:-0}" -gt 0 ] 2>/dev/null \
  && ok "Trino reads iceberg.lambda.trips ($TRINO_ROWS rows)" \
  || bad "Trino lakehouse query returned '${TRINO_ROWS:-none}'"
curl -fsS "$CUBE_URL/livez" >/dev/null 2>&1 \
  && ok "Cube API is live" || bad "Cube API is not live"
curl -fsS "$METABASE_URL/api/health" 2>/dev/null | grep -q '"status":"ok"' \
  && ok "Metabase is healthy" || bad "Metabase is not healthy"

step "Cube SQL API"
CUBE_ROWS=$(docker run --rm --network data-platform_default \
  -e PGPASSWORD="$CUBE_SQL_PASSWORD" postgres:16.9 \
  psql -h cube -p 15432 -U "$CUBE_SQL_USER" -d cube -tAc \
  "SELECT COUNT(*) FROM (SELECT vendor_id, MEASURE(vendor_revenue.revenue) FROM vendor_revenue GROUP BY 1) q;" 2>/dev/null | tr -d '[:space:]')
[ "$CUBE_ROWS" = "3" ] \
  && ok "Cube SQL API returns the three vendor rows" \
  || bad "Cube SQL query returned '$CUBE_ROWS' (run compose/verify/serving/verify-apps.sh to publish exports.trips_by_vendor)"

step "Metabase setup and Cube connection"
SETUP_OUT=$(bash ./setup-metabase.sh 2>&1)
if echo "$SETUP_OUT" | grep -q "METABASE-SETUP-OK"; then
  ok "Metabase is initialised and connected to Cube"
else
  bad "Metabase setup failed"
  echo "$SETUP_OUT" | tail -20
fi

SESSION=$(curl -fsS -X POST "$METABASE_URL/api/session" \
  -H 'Content-Type: application/json' \
  -d "$(jq -n --arg u "$ADMIN_EMAIL" --arg p "$ADMIN_PASSWORD" '{username:$u,password:$p}')" \
  2>/dev/null | jq -r '.id // empty')
if [ -n "$SESSION" ]; then
  DB_ID=$(curl -fsS "$METABASE_URL/api/database" -H "X-Metabase-Session: $SESSION" \
    2>/dev/null | jq -r '.data[]? | select(.name=="Cube semantic layer") | .id' | head -1)
  QUERY=$(jq -n --argjson db "${DB_ID:-0}" '{database:$db,type:"native",native:{query:"SELECT vendor_id, MEASURE(vendor_revenue.revenue) AS revenue FROM vendor_revenue GROUP BY 1 ORDER BY 2 DESC","template-tags":{}}}')
  MB_ROWS=$(curl -fsS -X POST "$METABASE_URL/api/dataset" \
    -H 'Content-Type: application/json' -H "X-Metabase-Session: $SESSION" \
    -d "$QUERY" 2>/dev/null | jq -r '.row_count // 0')
  [ "$MB_ROWS" = "3" ] \
    && ok "Metabase executes a Cube SQL question (3 rows)" || bad "Metabase Cube query returned '$MB_ROWS' rows"
else
  bad "Metabase login failed"
fi

echo
echo "cube/metabase verification: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
