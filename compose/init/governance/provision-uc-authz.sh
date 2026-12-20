#!/usr/bin/env bash
# Provision per-service Unity Catalog identities and grants for the authz mode.
#
# Each Dex client gets a UC user whose email is the opaque Dex subject (that is
# the claim UC resolves during token exchange) and whose externalId is the
# client id. Grants are idempotent: existing users/grants are left in place.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"

if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

: "${DEX_URL:=http://127.0.0.1:5556}"
UC_CONTAINER=data-platform-unitycatalog-1
UC_BASE=${UC_BASE:-http://127.0.0.1:18080/api/2.1/unity-catalog}
ADMIN_TOKEN=$(docker exec "$UC_CONTAINER" cat etc/conf/token.txt)
SCHEMAS=(bronze exports kappa kappa_flink lambda obs ops quarantine zava_bronze zava_silver zava_gold)
PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }

subject() { # client-id, secret
  local client=$1 secret=$2 token sub
  token=$(curl -fsS -X POST "$DEX_URL/token" \
    -H 'Content-Type: application/x-www-form-urlencoded' \
    -d "grant_type=client_credentials&client_id=$client&client_secret=$secret&scope=openid" \
    | jq -r .access_token)
  sub=$(printf '%s' "$token" | python3 -c '
import base64, json, sys
payload = sys.stdin.read().strip().split(".")[1]
payload += "=" * (-len(payload) % 4)
print(json.loads(base64.urlsafe_b64decode(payload))["sub"])
')
  printf '%s' "$sub"
}

uc() {
  docker exec "$UC_CONTAINER" sh -c \
    "TOKEN=\"$ADMIN_TOKEN\"; bin/uc --auth_token \"\$TOKEN\" $*" 2>&1
}

grant() { # securable-type, name, principal, privilege
  uc "permission create --securable_type '$1' --name '$2' --principal '$3' --privilege '$4'" >/dev/null
}

provision() { # name, client-id, secret, read-write
  local name=$1 client=$2 secret=$3 rw=$4 sub
  sub=$(subject "$client" "$secret")
  if [ -z "$sub" ]; then
    bad "$name: could not obtain a Dex subject"
    return
  fi
  uc "user create --name '$name' --email '$sub' --external_id '$client'" >/dev/null \
    && ok "$name: user created" || ok "$name: user already present"
  grant catalog platform "$sub" 'USE CATALOG'
  grant catalog platform "$sub" 'SELECT'
  if [ "$rw" = 1 ]; then
    grant catalog platform "$sub" 'MODIFY'
    grant catalog platform "$sub" 'CREATE SCHEMA'
  fi
  for schema in "${SCHEMAS[@]}"; do
    grant schema "platform.$schema" "$sub" 'USE SCHEMA'
    grant schema "platform.$schema" "$sub" 'SELECT'
    if [ "$rw" = 1 ]; then
      grant schema "platform.$schema" "$sub" 'MODIFY'
      grant schema "platform.$schema" "$sub" 'CREATE TABLE'
    fi
    # This UC build checks table metadata against table-level privileges.
    tables=$(curl -fsS "$UC_BASE/tables?catalog_name=platform&schema_name=$schema" \
      -H "Authorization: Bearer $ADMIN_TOKEN" 2>/dev/null | jq -r '.tables[]?.name')
    for table in $tables; do
      grant table "platform.$schema.$table" "$sub" 'SELECT'
      [ "$rw" = 1 ] && grant table "platform.$schema.$table" "$sub" 'MODIFY'
    done
  done
  ok "$name: grants applied"
  echo "    principal=$sub external_id=$client"
}

provision_product() { # name, client-id, secret
  local name=$1 client=$2 secret=$3 sub
  sub=$(subject "$client" "$secret")
  if [ -z "$sub" ]; then
    bad "$name: could not obtain a Dex subject"
    return
  fi
  uc "user create --name '$name' --email '$sub' --external_id '$client'" >/dev/null \
    && ok "$name: product principal user created" || ok "$name: product principal already present"
  # Base logical-isolation grants: product principals create their own
  # namespaces/tables through the control plane; finer per-schema scoping is
  # tracked as a DP-T-007 follow-up.
  grant catalog platform "$sub" 'USE CATALOG'
  grant catalog platform "$sub" 'SELECT'
  grant catalog platform "$sub" 'MODIFY'
  grant catalog platform "$sub" 'CREATE SCHEMA'
  ok "$name: product principal catalog grants applied"
  echo "    principal=$sub external_id=$client"
}

step() { echo "== $1"; }

step "provision service identities"
provision "Svc Platform" svc-platform "${DEX_PLATFORM_CLIENT_SECRET:?}" 1
provision "Svc Serving" svc-serving "${DEX_SERVING_CLIENT_SECRET:?}" 0
provision "Svc Agents" svc-agents "${DEX_AGENTS_CLIENT_SECRET:?}" 0

step "provision product service principals"
provision_product "Product Orders Deploy" product-orders-deploy "${DEX_PRODUCT_ORDERS_DEPLOY_CLIENT_SECRET:-change-me-product-orders-deploy}"
provision_product "Product Orders Runtime" product-orders-runtime "${DEX_PRODUCT_ORDERS_RUNTIME_CLIENT_SECRET:-change-me-product-orders-runtime}"
provision_product "Product Catalog Deploy" product-catalog-deploy "${DEX_PRODUCT_CATALOG_DEPLOY_CLIENT_SECRET:-change-me-product-catalog-deploy}"
provision_product "Product Catalog Runtime" product-catalog-runtime "${DEX_PRODUCT_CATALOG_RUNTIME_CLIENT_SECRET:-change-me-product-catalog-runtime}"
provision_product "Product Analytics Deploy" product-analytics-deploy "${DEX_PRODUCT_ANALYTICS_DEPLOY_CLIENT_SECRET:-change-me-product-analytics-deploy}"
provision_product "Product Analytics Runtime" product-analytics-runtime "${DEX_PRODUCT_ANALYTICS_RUNTIME_CLIENT_SECRET:-change-me-product-analytics-runtime}"

echo
echo "uc authz provisioning: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
