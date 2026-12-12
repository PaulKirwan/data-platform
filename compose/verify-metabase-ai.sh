#!/usr/bin/env bash
# Verify Metabase's AI provider connection to the Workbench Model Gateway.
set -uo pipefail
cd "$(dirname "$0")"

if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

METABASE_URL=${METABASE_URL:-http://127.0.0.1:13001}
ADMIN_EMAIL=${METABASE_ADMIN_EMAIL:-admin@data-platform.local}
ADMIN_PASSWORD=${METABASE_ADMIN_PASSWORD:-DataPlatform!2026}
MODEL=${METABASE_LLM_MODEL:-deepseek-v4.1-flash}

PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }

SESSION=$(curl -fsS -X POST "$METABASE_URL/api/session" \
  -H 'Content-Type: application/json' \
  -d "$(jq -n --arg u "$ADMIN_EMAIL" --arg p "$ADMIN_PASSWORD" '{username:$u,password:$p}')" \
  2>/dev/null | jq -r '.id // empty')
if [ -z "$SESSION" ]; then
  bad "Metabase login failed"
  echo "metabase AI verification: $PASS passed, $FAIL failed"
  exit 1
fi
ok "Metabase login"

PROVIDERS=$(curl -fsS "$METABASE_URL/api/llm/providers" -H "X-Metabase-Session: $SESSION" 2>/dev/null)
if printf '%s' "$PROVIDERS" | jq -e '.[] | select(.source=="env" and .usable==true)' >/dev/null 2>&1; then
  ok "environment LLM provider is usable"
else
  bad "environment LLM provider is not usable"
fi
if printf '%s' "$PROVIDERS" | jq -e --arg m "$MODEL" '.[] | select(.config["base-url"] | test("8699"))' >/dev/null 2>&1; then
  ok "provider points at the Workbench gateway"
else
  bad "provider is not pointed at the Workbench gateway"
fi

MODELS=$(curl -fsS "$METABASE_URL/api/llm/models" -H "X-Metabase-Session: $SESSION" 2>/dev/null)
if printf '%s' "$MODELS" | jq -e --arg m "$MODEL" '.[] | .models[]? | select(.id==$m)' >/dev/null 2>&1; then
  ok "Metabase lists the gateway model ($MODEL)"
else
  bad "Metabase does not list $MODEL"
fi

echo
echo "metabase AI verification: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
