#!/usr/bin/env bash
# Verify Dex service tokens, UC token exchange and enforced UC authorization.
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
UC_URL=${UC_URL:-http://127.0.0.1:18080}
UC_ISSUER=${DEX_ISSUER:-http://dex:5556}
UC_AUTH_URL=${UC_AUTH_URL:-http://127.0.0.1:18080/api/1.0/unity-control/auth/tokens}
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

DEX_RESPONSE=$(curl -fsS -X POST "$DEX_URL/token" \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d "grant_type=client_credentials&client_id=svc-serving&client_secret=${DEX_SERVING_CLIENT_SECRET:-}&scope=openid" \
  2>/dev/null)
if printf '%s' "$DEX_RESPONSE" | jq -e '.access_token | length > 20' >/dev/null 2>&1; then
  ok "service token issued for svc-serving"
else
  bad "service token exchange failed"
fi

AUDIENCE=$(printf '%s' "$DEX_RESPONSE" | python3 -c '
import base64, json, sys
token = json.load(sys.stdin).get("access_token", "")
payload = token.split(".")[1]
payload += "=" * (-len(payload) % 4)
print(json.loads(base64.urlsafe_b64decode(payload)).get("aud", ""))
' 2>/dev/null)
[ "$AUDIENCE" = "svc-serving" ] \
  && ok "token audience is svc-serving" || bad "unexpected audience: $AUDIENCE"

HUMAN_RESPONSE=$(curl -fsS -X POST "$DEX_URL/token" \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode 'grant_type=password' \
  --data-urlencode 'username=alice@data-platform.local' \
  --data-urlencode 'password=password' \
  --data-urlencode 'client_id=control-plane' \
  --data-urlencode 'scope=openid profile email groups' 2>/dev/null)
if printf '%s' "$HUMAN_RESPONSE" | python3 -c '
import base64, json, sys
token = json.load(sys.stdin).get("access_token", "")
if not token: raise SystemExit(1)
payload = token.split(".")[1]
payload += "=" * (-len(payload) % 4)
claims = json.loads(base64.urlsafe_b64decode(payload))
assert claims.get("aud") == "control-plane", claims
assert "product-builders" in claims.get("groups", []), claims
' 2>/dev/null; then
  ok "local user OIDC token has control-plane audience and groups claim"
else
  bad "local user OIDC token missing audience/groups"
fi

PRODUCT_RESPONSE=$(curl -fsS -X POST "$DEX_URL/token" \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode 'grant_type=client_credentials' \
  --data-urlencode 'client_id=product-orders-deploy' \
  --data-urlencode "client_secret=${DEX_PRODUCT_ORDERS_DEPLOY_CLIENT_SECRET:-change-me-product-orders-deploy}" \
  --data-urlencode 'scope=openid groups' 2>/dev/null)
if printf '%s' "$PRODUCT_RESPONSE" | python3 -c '
import base64, json, sys
token = json.load(sys.stdin).get("access_token", "")
payload = token.split(".")[1]
payload += "=" * (-len(payload) % 4)
claims = json.loads(base64.urlsafe_b64decode(payload))
assert claims.get("aud") == "product-orders-deploy", claims
assert "product-deployers" in claims.get("groups", []), claims
' 2>/dev/null; then
  ok "product service-principal token has product-deployers group claim"
else
  bad "product service-principal token missing group claim"
fi

AUTHZ=$(docker exec data-platform-unitycatalog-1 \
  sh -c 'grep "^server.authorization=" etc/conf/server.properties' 2>/dev/null)
[ "$AUTHZ" = "server.authorization=enable" ] \
  && ok "UC authorization is enabled" \
  || bad "UC authorization is not enabled: $AUTHZ"

ANON=$(curl -sS -o /dev/null -w '%{http_code}' "$UC_URL/api/2.1/unity-catalog/catalogs")
[ "$ANON" = "401" ] \
  && ok "anonymous catalog access is rejected (401)" \
  || bad "anonymous catalog access returned $ANON"

DEX_TOKEN=$(printf '%s' "$DEX_RESPONSE" | jq -r .access_token)
UC_TOKEN=$(curl -fsS -X POST "$UC_AUTH_URL" \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d "grant_type=urn:ietf:params:oauth:grant-type:token-exchange&subject_token=$DEX_TOKEN&subject_token_type=urn:ietf:params:oauth:token-type:jwt&requested_token_type=urn:ietf:params:oauth:token-type:access_token" \
  2>/dev/null | jq -r .access_token)
TABLE_CODE=$(curl -sS -o /dev/null -w '%{http_code}' \
  "$UC_URL/api/2.1/unity-catalog/tables/platform.kappa.trips" \
  -H "Authorization: Bearer ${UC_TOKEN:-}")
[ "$TABLE_CODE" = "200" ] \
  && ok "exchanged UC token reads kappa.trips metadata" \
  || bad "exchanged UC token table read returned $TABLE_CODE"

echo
echo "idp verification: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
