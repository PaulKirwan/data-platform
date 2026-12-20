#!/usr/bin/env bash
# Create TLC saved questions and a dashboard in Metabase through Cube SQL.
# Idempotent: questions and the dashboard are matched by name.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"

if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

METABASE_URL=${METABASE_URL:-http://127.0.0.1:13001}
ADMIN_EMAIL=${METABASE_ADMIN_EMAIL:-admin@data-platform.local}
ADMIN_PASSWORD=${METABASE_ADMIN_PASSWORD:-DataPlatform!2026}

SESSION=$(curl -fsS -X POST "$METABASE_URL/api/session" \
  -H 'Content-Type: application/json' \
  -d "$(jq -n --arg u "$ADMIN_EMAIL" --arg p "$ADMIN_PASSWORD" '{username:$u,password:$p}')" \
  | jq -r '.id // empty')
[ -n "$SESSION" ] || { echo "error: Metabase login failed" >&2; exit 1; }

DB_ID=$(curl -fsS "$METABASE_URL/api/database" -H "X-Metabase-Session: $SESSION" \
  | jq -r '.data[]? | select(.name=="Cube semantic layer") | .id' | head -1)
[ -n "$DB_ID" ] || { echo "error: Cube database connection not found; run compose/init/analytics/setup-metabase.sh" >&2; exit 1; }

card_id() {
  curl -fsS "$METABASE_URL/api/card" -H "X-Metabase-Session: $SESSION" \
    | jq -r --arg n "$1" '.[]? | select(.name==$n and (.archived|not)) | .id' | head -1
}

get_or_create_card() {
  local name="$1" sql="$2" display="$3" viz="$4"
  local id
  id=$(card_id "$name")
  if [ -n "$id" ] && [ "$id" != "null" ]; then
    echo "$id"
    return
  fi
  jq -n --argjson db "$DB_ID" --arg name "$name" --arg sql "$sql" \
    --arg display "$display" --argjson viz "$viz" \
    '{name:$name,type:"question",display:$display,visualization_settings:$viz,
      dataset_query:{database:$db,type:"native",native:{query:$sql}}}' \
    | curl -fsS -X POST "$METABASE_URL/api/card" \
        -H 'Content-Type: application/json' -H "X-Metabase-Session: $SESSION" \
        -d @- | jq -r '.id'
}

TRIPS_BY_VENDOR=$(get_or_create_card "TLC — Trips by vendor" \
  "SELECT vendor_id, MEASURE(trips.count) AS trips FROM trips GROUP BY 1 ORDER BY 2 DESC" \
  "bar" '{"graph.dimensions":["vendor_id"],"graph.metrics":["trips"]}')

REVENUE_BY_VENDOR=$(get_or_create_card "TLC — Revenue by vendor" \
  "SELECT vendor_id, MEASURE(trips.revenue) AS revenue FROM trips GROUP BY 1 ORDER BY 2 DESC" \
  "bar" '{"graph.dimensions":["vendor_id"],"graph.metrics":["revenue"]}')

DAILY_TRIPS=$(get_or_create_card "TLC — Daily trip volume" \
  "SELECT date_trunc('day', pickup_datetime) AS day, MEASURE(trips.count) AS trips FROM trips GROUP BY 1 ORDER BY 1" \
  "line" '{"graph.dimensions":["day"],"graph.metrics":["trips"]}')

DAILY_REVENUE=$(get_or_create_card "TLC — Daily revenue" \
  "SELECT date_trunc('day', pickup_datetime) AS day, MEASURE(trips.revenue) AS revenue FROM trips GROUP BY 1 ORDER BY 1" \
  "line" '{"graph.dimensions":["day"],"graph.metrics":["revenue"]}')

TOP_ZONES=$(get_or_create_card "TLC — Top pickup zones" \
  "SELECT pickup_location_id, MEASURE(trips.count) AS trips FROM trips GROUP BY 1 ORDER BY 2 DESC LIMIT 10" \
  "bar" '{"graph.dimensions":["pickup_location_id"],"graph.metrics":["trips"]}')

VENDOR_TABLE=$(get_or_create_card "TLC — Vendor performance" \
  "SELECT vendor_id, MEASURE(trips.count) AS trips, MEASURE(trips.revenue) AS revenue, MEASURE(trips.average_fare) AS avg_fare, MEASURE(trips.average_distance) AS avg_distance FROM trips GROUP BY 1 ORDER BY 2 DESC" \
  "table" '{}')

DASH_ID=$(curl -fsS "$METABASE_URL/api/dashboard" -H "X-Metabase-Session: $SESSION" \
  | jq -r '.[]? | select(.name=="TLC Trip Analytics" and (.archived|not)) | .id' | head -1)
if [ -z "$DASH_ID" ] || [ "$DASH_ID" = "null" ]; then
  DASH_ID=$(jq -n '{name:"TLC Trip Analytics",description:"TLC volumes, revenue, zones and vendor performance through Cube"}' \
    | curl -fsS -X POST "$METABASE_URL/api/dashboard" \
        -H 'Content-Type: application/json' -H "X-Metabase-Session: $SESSION" -d @- | jq -r '.id')
  echo "Created dashboard $DASH_ID"
else
  echo "Dashboard already present (id=$DASH_ID)"
fi

# Preserve existing dashcard IDs where the card is already on the dashboard.
EXISTING=$(curl -fsS "$METABASE_URL/api/dashboard/$DASH_ID" -H "X-Metabase-Session: $SESSION")
build_dashcard() {
  local card="$1" row="$2" col="$3" sx="$4" sy="$5" new_id="$6"
  local existing_id
  existing_id=$(printf '%s' "$EXISTING" | jq -r --argjson c "$card" '.dashcards[]? | select(.card_id==$c) | .id' | head -1)
  [ -n "$existing_id" ] || existing_id=$new_id
  jq -n --argjson id "$existing_id" --argjson card "$card" --argjson row "$row" \
    --argjson col "$col" --argjson sx "$sx" --argjson sy "$sy" \
    '{id:$id,card_id:$card,row:$row,col:$col,size_x:$sx,size_y:$sy}'
}
DASHCARDS=$(jq -n \
  --argjson a "$(build_dashcard "$TRIPS_BY_VENDOR" 0 0 12 6 -1)" \
  --argjson b "$(build_dashcard "$REVENUE_BY_VENDOR" 0 12 12 6 -2)" \
  --argjson c "$(build_dashcard "$DAILY_TRIPS" 6 0 24 6 -3)" \
  --argjson d "$(build_dashcard "$DAILY_REVENUE" 12 0 24 6 -4)" \
  --argjson e "$(build_dashcard "$TOP_ZONES" 18 0 12 6 -5)" \
  --argjson f "$(build_dashcard "$VENDOR_TABLE" 18 12 12 6 -6)" \
  '{dashcards:[$a,$b,$c,$d,$e,$f]}')
printf '%s' "$DASHCARDS" | curl -fsS -X PUT "$METABASE_URL/api/dashboard/$DASH_ID" \
  -H 'Content-Type: application/json' -H "X-Metabase-Session: $SESSION" -d @- >/dev/null

echo "METABASE-REPORTS-OK dashboard_id=$DASH_ID cards=6"
