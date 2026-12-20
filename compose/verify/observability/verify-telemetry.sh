#!/usr/bin/env bash
# Verify the OTLP/HTTP producer -> collector -> Kafka path.
#
# Starts a standalone collector with the repository config, emits one log,
# metric, trace and audit record through src/alembic_platform/core/telemetry.py, and checks that
# each record reaches its telemetry.live.* topic.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"

PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }
step(){ echo "== $1"; }

COLLECTOR=verify-otel
PRODUCER=verify-telemetry-producer

cleanup() {
  docker rm -f "$COLLECTOR" "$PRODUCER" >/dev/null 2>&1 || true
}
trap cleanup EXIT

step "collector starts with the four signal pipelines"
cleanup
if docker run -d --name "$COLLECTOR" --network data-platform_default \
  -v "$ROOT/iac/observability/otel/collector-config.yaml:/etc/iac/observability/otel/config.yaml:ro" \
  otel/opentelemetry-collector-contrib:0.120.0 \
  --config=/etc/iac/observability/otel/config.yaml >/dev/null 2>&1; then
  ok "collector container started"
else
  bad "collector container failed to start"
fi

for _ in $(seq 1 30); do
  docker logs "$COLLECTOR" 2>&1 | grep -q "Everything is ready" && break
  sleep 1
done
if docker logs "$COLLECTOR" 2>&1 | grep -q "Everything is ready"; then
  ok "collector config accepted"
else
  bad "collector did not become ready"
  docker logs "$COLLECTOR" 2>&1 | tail -10
fi

step "producer emits all four signals"
SMOKE=$(mktemp)
cat > "$SMOKE" <<'PY'
from alembic_platform.core import telemetry

service = "verify-telemetry"
telemetry_arch = "SYS-DATA-PLATFORM.CNT-TELEMETRY"
assert telemetry.emit_log(service, telemetry_arch, "telemetry-verify-log")
assert telemetry.emit_metric(service, telemetry_arch, "telemetry-verify-metric", 1.0)
assert telemetry.emit_trace(service, telemetry_arch, "telemetry-verify-trace")
assert telemetry.emit_audit(service, telemetry_arch, "telemetry-verify-audit")
assert telemetry.flush(5.0)
print("TELEMETRY-EMIT-OK")
PY
if docker run --rm --name "$PRODUCER" --network data-platform_default \
  -v "$ROOT/src:/app/src:ro" -v "$SMOKE:/smoke.py:ro" \
  -w /app -e PYTHONPATH=/app/src \
  -e OTEL_EXPORTER_OTLP_ENDPOINT=http://"$COLLECTOR":4318 \
  python:3.12-slim python /smoke.py 2>&1 | grep -q TELEMETRY-EMIT-OK; then
  ok "producer emitted logs, metrics, traces and audit"
else
  bad "producer emission failed"
fi
rm -f "$SMOKE"

sleep 3
step "Kafka topics receive the matching signal"
for pair in \
  "telemetry.live.logs:telemetry-verify-log" \
  "telemetry.live.metrics:telemetry-verify-metric" \
  "telemetry.live.traces:telemetry-verify-trace" \
  "telemetry.live.audit:telemetry-verify-audit"; do
  topic=${pair%%:*}
  marker=${pair##*:}
  found=0
  for _ in 1 2 3; do
    if docker exec data-platform-kafka-1 sh -c \
      "/opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 \
       --topic $topic --from-beginning --timeout-ms 20000 2>/dev/null" \
      | grep -q "$marker"; then
      found=1
      break
    fi
    sleep 2
  done
  if [ "$found" -eq 1 ]; then
    ok "$topic contains $marker"
  else
    bad "$topic missing $marker"
  fi
done

echo
echo "telemetry: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
