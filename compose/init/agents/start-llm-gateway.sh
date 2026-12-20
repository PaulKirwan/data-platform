#!/usr/bin/env bash
# Start the external Workbench Model Gateway used by Metabase's AI features.
# The gateway lives in the local-ai-tools repository; this script reads its
# existing runtime token and binds it so the Metabase container can reach it.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"

REPO=${LOCAL_AI_TOOLS_DIR:-$HOME/repos/local-ai-tools}
TOKEN_FILE=${WORKBENCH_TOKEN_FILE:-$HOME/.workbench/gateway-token}
LOG_FILE=${WORKBENCH_GATEWAY_LOG:-$HOME/.workbench/gateway-compose.log}
PORT=${WORKBENCH_GATEWAY_PORT:-8699}

[ -x "$REPO/src/workbench/gateway/node_modules/.bin/esbuild" ] || {
  echo "error: gateway dependencies not installed in $REPO" >&2
  exit 1
}
[ -f "$TOKEN_FILE" ] || {
  echo "error: gateway token not found at $TOKEN_FILE" >&2
  exit 1
}

TOKEN=$(cat "$TOKEN_FILE")
if curl -fsS "http://127.0.0.1:$PORT/v1/models" \
  -H "Authorization: Bearer $TOKEN" >/dev/null 2>&1; then
  echo "LLM-GATEWAY-OK already running on port $PORT"
  exit 0
fi

nohup env \
  WORKBENCH_GATEWAY_TOKEN="$TOKEN" \
  WORKBENCH_GATEWAY_HOST=0.0.0.0 \
  WORKBENCH_GATEWAY_PORT="$PORT" \
  WORKBENCH_ROUTER_URL="${WORKBENCH_ROUTER_URL:-http://127.0.0.1:8082}" \
  npm start --prefix "$REPO/src/workbench/gateway" \
  > "$LOG_FILE" 2>&1 &
PID=$!

for _ in $(seq 1 30); do
  if curl -fsS "http://127.0.0.1:$PORT/v1/models" \
    -H "Authorization: Bearer $TOKEN" >/dev/null 2>&1; then
    echo "LLM-GATEWAY-OK pid=$PID port=$PORT log=$LOG_FILE"
    exit 0
  fi
  sleep 1
done

echo "error: gateway did not become ready; see $LOG_FILE" >&2
exit 1
