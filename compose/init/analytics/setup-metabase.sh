#!/usr/bin/env bash
# Idempotently initialise Metabase and connect it to Cube's SQL API.
# @arch-rel: REL-METABASE-CUBE-01
# @arch-rel: REL-METABASE-METABASE-01
# @arch-rel: REL-ANALYST-CUBE-01
# @arch-rel: REL-ANALYST-METABASE-01
# @arch-rel: REL-DEV-CUBE-01
# @arch-rel: REL-PORTAL-CUBE-01
# @arch-rel: REL-PORTAL-METABASE-01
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
ADMIN_FIRST_NAME=${METABASE_ADMIN_FIRST_NAME:-Platform}
ADMIN_LAST_NAME=${METABASE_ADMIN_LAST_NAME:-Admin}
CUBE_SQL_USER=${CUBE_SQL_USER:-cube}
CUBE_SQL_PASSWORD=${CUBE_SQL_PASSWORD:-change-me-cube-sql}

for _ in $(seq 1 90); do
  curl -fsS "$METABASE_URL/api/health" >/dev/null 2>&1 && break
  sleep 2
done
curl -fsS "$METABASE_URL/api/health" >/dev/null 2>&1 || {
  echo "error: Metabase is not healthy at $METABASE_URL" >&2
  exit 1
}

PROPS=$(curl -fsS "$METABASE_URL/api/session/properties")
HAS_SETUP=$(printf '%s' "$PROPS" | jq -r '."has-user-setup"')
if [ "$HAS_SETUP" != "true" ]; then
  TOKEN=$(printf '%s' "$PROPS" | jq -r '."setup-token"')
  [ -n "$TOKEN" ] && [ "$TOKEN" != "null" ] || {
    echo "error: Metabase setup token missing" >&2
    exit 1
  }
  PAYLOAD=$(jq -n \
    --arg token "$TOKEN" \
    --arg first "$ADMIN_FIRST_NAME" \
    --arg last "$ADMIN_LAST_NAME" \
    --arg email "$ADMIN_EMAIL" \
    --arg password "$ADMIN_PASSWORD" \
    '{
      token: $token,
      user: {
        first_name: $first,
        last_name: $last,
        email: $email,
        password: $password,
        site_name: "Alembic"
      },
      prefs: {site_name: "Alembic", allow_tracking: false}
    }')
  curl -fsS -X POST "$METABASE_URL/api/setup" \
    -H 'Content-Type: application/json' -d "$PAYLOAD" >/dev/null
  echo "Metabase setup complete"
else
  echo "Metabase setup already complete"
fi

SESSION=$(curl -fsS -X POST "$METABASE_URL/api/session" \
  -H 'Content-Type: application/json' \
  -d "$(jq -n --arg u "$ADMIN_EMAIL" --arg p "$ADMIN_PASSWORD" '{username:$u,password:$p}')" \
  | jq -r '.id // empty')
[ -n "$SESSION" ] || {
  echo "error: cannot log in as $ADMIN_EMAIL; set METABASE_ADMIN_* in compose/.env" >&2
  exit 1
}

DBS=$(curl -fsS "$METABASE_URL/api/database" -H "X-Metabase-Session: $SESSION")
DB_ID=$(printf '%s' "$DBS" | jq -r '.data[]? | select(.name=="Cube semantic layer") | .id' | head -1)
if [ -z "$DB_ID" ] || [ "$DB_ID" = "null" ]; then
  PAYLOAD=$(jq -n \
    --arg user "$CUBE_SQL_USER" \
    --arg password "$CUBE_SQL_PASSWORD" \
    '{
      engine: "postgres",
      name: "Cube semantic layer",
      details: {
        host: "cube",
        port: 15432,
        db: "cube",
        user: $user,
        password: $password,
        ssl: false
      },
      is_full_sync: true,
      is_on_demand: false,
      schedules: {}
    }')
  DB_ID=$(curl -fsS -X POST "$METABASE_URL/api/database" \
    -H 'Content-Type: application/json' -H "X-Metabase-Session: $SESSION" \
    -d "$PAYLOAD" | jq -r '.id')
  echo "Added Cube database (id=$DB_ID)"
else
  echo "Cube database already present (id=$DB_ID)"
fi

curl -fsS -X POST "$METABASE_URL/api/database/$DB_ID/sync_schema" \
  -H "X-Metabase-Session: $SESSION" >/dev/null 2>&1 || true
echo "METABASE-SETUP-OK database_id=$DB_ID"
