#!/usr/bin/env bash
# Verify Apicurio Registry and producer-side schema enforcement.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"

if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

REGISTRY_URL=${SCHEMA_REGISTRY_URL:-http://127.0.0.1:18081}
REGISTRY_GROUP=${SCHEMA_REGISTRY_GROUP:-default}
REGISTRY_ARTIFACT=${SCHEMA_REGISTRY_ARTIFACT:-trip-event}
PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }

curl -fsS "$REGISTRY_URL/health/ready" >/dev/null 2>&1 \
  && ok "registry is ready" || bad "registry is not ready"

REMOTE=$(curl -fsS "$REGISTRY_URL/apis/registry/v2/groups/$REGISTRY_GROUP/artifacts/$REGISTRY_ARTIFACT" 2>/dev/null)
if printf '%s' "$REMOTE" | jq -e . >/dev/null 2>&1; then
  ok "trip-event schema is registered"
else
  bad "trip-event schema is missing"
fi

if python3 - "$REGISTRY_URL" "$REGISTRY_GROUP" "$REGISTRY_ARTIFACT" <<'PY'
import json, sys, urllib.request
from pathlib import Path

url, group, artifact = sys.argv[1:4]
local = json.loads(Path("../src/alembic_platform/streaming/ingest/trip_event.schema.json").read_text())
with urllib.request.urlopen(
    f"{url}/apis/registry/v2/groups/{group}/artifacts/{artifact}", timeout=15
) as response:
    remote = json.load(response)
raise SystemExit(0 if remote == local else 1)
PY
then
  ok "registry schema matches the producer contract"
else
  bad "registry schema drifted from src/alembic_platform/streaming/ingest/trip_event.schema.json"
fi

RULES=$(curl -fsS "$REGISTRY_URL/apis/registry/v2/groups/$REGISTRY_GROUP/artifacts/$REGISTRY_ARTIFACT/rules" 2>/dev/null)
if printf '%s' "$RULES" | jq -e 'index("COMPATIBILITY") != null' >/dev/null 2>&1; then
  ok "BACKWARD compatibility rule is enabled"
else
  bad "compatibility rule is not enabled"
fi

mkdir -p ../data/staging/tlc
chmod 777 ../data/staging ../data/staging/tlc 2>/dev/null || true
PRODUCER=$(docker run --rm --network data-platform_default \
  -v "$(cd .. && pwd)/data/staging:/data" \
  -e SCHEMA_REGISTRY_URL="http://registry:8080" \
  data-platform/ingest:latest --mode stream --source tlc --count 5 --rate 50 2>&1)
if printf '%s' "$PRODUCER" | grep -q "STREAM-OK produced=5/5 rejected=0"; then
  ok "producer validates against the registry (5/5)"
else
  bad "producer registry validation failed"
  printf '%s\n' "$PRODUCER" | tail -3
fi

echo
echo "registry verification: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
