#!/usr/bin/env bash
# Verify the Dex OIDC provider and the UC authorization gate.
# UC authorization is intentionally disabled on the reference stack; this
# script proves the IdP issues service tokens and that the gate is closed.
set -uo pipefail
cd "$(dirname "$0")"

if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

DEX_URL=${DEX_URL:-http://127.0.0.1:5556}
UC_URL=${UC_URL:-http://127.0.0.1:18080}
UC_ISSUER=${DEX_ISSUER:-http://dex:5556}
PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }

DISCOVERY=$(curl -fsS "$DEX_URL/.well-known/openid-configuration" 2>/dev/null)
if printf '%s' "$DISCOVERY" | jq -e --arg i "$UC_ISSUER" '.issuer == $i' >/dev/null 2>&1; then
  ok "Dex discovery advertises $UC_ISSUER"
else
  bad "Dex discovery issuer mismatch"
fi
if printf '%s' "$DISCOVERY" | jq -e '.grant_types_supported | index("client_credentials") != null' >/dev/null 2>&1; then
  ok "client_credentials grant is enabled"
else
  bad "client_credentials grant is not enabled"
fi

TOKEN_RESPONSE=$(curl -fsS -X POST "$DEX_URL/token" \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d "grant_type=client_credentials&client_id=unitycatalog&client_secret=${DEX_UC_CLIENT_SECRET:-}&scope=openid" \
  2>/dev/null)
if printf '%s' "$TOKEN_RESPONSE" | jq -e '.access_token | length > 20' >/dev/null 2>&1; then
  ok "service token issued for the unitycatalog client"
else
  bad "service token exchange failed"
fi

AUDIENCE=$(printf '%s' "$TOKEN_RESPONSE" | python3 -c '
import base64, json, sys
token = json.load(sys.stdin).get("access_token", "")
payload = token.split(".")[1]
payload += "=" * (-len(payload) % 4)
claims = json.loads(base64.urlsafe_b64decode(payload))
print(claims.get("aud", ""))
' 2>/dev/null)
[ "$AUDIENCE" = "unitycatalog" ] \
  && ok "token audience is unitycatalog" || bad "unexpected audience: $AUDIENCE"

AUTHZ=$(docker exec data-platform-unitycatalog-1 \
  sh -c 'grep "^server.authorization=" etc/conf/server.properties' 2>/dev/null)
[ "$AUTHZ" = "server.authorization=disable" ] \
  && ok "UC authorization is gated off (migration pending)" \
  || bad "UC authorization state is not the expected gate: $AUTHZ"

echo
echo "idp verification: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
