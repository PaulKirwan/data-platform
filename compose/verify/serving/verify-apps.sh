#!/usr/bin/env bash
# Extended application verification — UIs, streaming extras, event apps,
# telemetry pipeline, replay, DLQ, compute access paths and agents.
# Requires: foundation up, workloads verified, images built, fetched jars.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"
set -a; source ./.env; set +a

PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }
step(){ echo "== $1"; }
dex_token() {
  curl -fsS -X POST "${DEX_URL:-http://127.0.0.1:5556}/token" \
    -H 'Content-Type: application/x-www-form-urlencoded' \
    -d "grant_type=client_credentials&client_id=$1&client_secret=$2&scope=openid" \
    2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin).get("access_token", ""))' 2>/dev/null
}

JARS="$ROOT/iac/spike/jars"
SPARK="apache/spark:4.1.4-python3"
SPARK_JARS="/opt/jars/iceberg-spark-runtime-4.1_2.13-1.11.0.jar,/opt/jars/iceberg-aws-bundle-1.11.0.jar,/opt/jars/spark-sql-kafka-0-10_2.13-4.1.4.jar,/opt/jars/spark-token-provider-kafka-0-10_2.13-4.1.4.jar,/opt/jars/commons-pool2-2.12.1.jar,/opt/jars/kafka-clients-3.9.0.jar"
APPS="data-platform/apps:latest"
TOKEN_MOUNT="-v $ROOT/data/uc-tokens:/tokens:ro"
TOKEN_ENV="-e UC_TOKEN_FILE=/tokens/platform.token -e PYTHONPATH=/app/src"
UC_TOKEN=$(cat "$ROOT/data/uc-tokens/platform.token")
COMPOSE="docker compose -p data-platform -f docker-compose.yml --profile apps --profile compute"

docker run $TOKEN_MOUNT $TOKEN_ENV --rm -v "$ROOT/data:/d" alpine:latest sh -c 'mkdir -p /d/staging /d/checkpoints /d/ontology /d/alerts /d/grafana /d/notebooks && chmod 777 /d/staging /d/checkpoints /d/ontology /d/alerts /d/grafana /d/notebooks' >/dev/null 2>&1
# ensure the newer topics exist (kafka-init only ran at first boot)
docker exec data-platform-kafka-1 sh -c 'for t in trips.processed telemetry.replay.logs; do /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic "$t" --partitions 1 --replication-factor 1 >/dev/null 2>&1; done' 2>/dev/null || true
docker build -q -f "$ROOT/src/Dockerfile.apps" -t "$APPS" "$ROOT/src" >/dev/null 2>&1
docker build -q -f "$ROOT/src/alembic_platform/streaming/ingest/Dockerfile" -t data-platform/ingest:latest "$ROOT/src" >/dev/null 2>&1
docker build -q -t data-platform/webapp:latest "$ROOT/src/alembic_platform/serving/webapp" >/dev/null 2>&1
$COMPOSE up -d registry >/dev/null 2>&1
for _ in $(seq 1 60); do
  curl -fsS http://127.0.0.1:18081/health/ready >/dev/null 2>&1 && break
  sleep 2
done

step "lambda speed layer (kappa-parallel streaming view)"
docker rm -f verify-producer >/dev/null 2>&1
docker run $TOKEN_MOUNT $TOKEN_ENV -d --name verify-producer --network data-platform_default \
  -e SCHEMA_REGISTRY_URL=http://registry:8080 -v "$ROOT/data/staging:/data" \
  data-platform/ingest:latest --mode stream --source tlc --count 60 --rate 10 >/dev/null 2>&1
if docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -v "$ROOT/data/checkpoints:/opt/checkpoints" \
  -e UC_CATALOG=platform -e RUN_SECONDS=40 -e TRIGGER_SECONDS=10 \
  "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" --jars "$SPARK_JARS" \
  /opt/pipelines/lambda_stream.py 2>&1 | grep -E "LAMBDA-OK rows=[1-9]" >/dev/null; then
  ok "lambda.trips streamed rows"
else
  bad "lambda stream failed"
fi
docker rm -f verify-producer >/dev/null 2>&1

step "telemetry landing + rollup + replay"
docker exec data-platform-kafka-1 sh -c "printf '{\"resourceLogs\":[{\"body\":\"telemetry-landing-marker\"}]}\n' | /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server localhost:9092 --topic telemetry.live.logs >/dev/null 2>&1"
if docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -v "$ROOT/data/checkpoints:/opt/checkpoints" \
  -e UC_CATALOG=platform -e RUN_SECONDS=35 -e TRIGGER_SECONDS=5 \
  "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" --jars "$SPARK_JARS" \
  /opt/pipelines/telemetry_landing.py 2>&1 | grep -E "TELEMETRY-OK rows=[1-9]" >/dev/null; then
  ok "telemetry landed to obs tables"
else
  bad "telemetry landing failed"
fi
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/rollup.py 2>&1 | grep -E "ROLLUP-OK" >/dev/null \
  && ok "telemetry rollups built" || bad "rollup failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/replay.py 2>&1 | grep -E "REPLAY-OK" >/dev/null \
  && ok "telemetry replay emitted" || bad "replay failed"

step "reconciliation + maintenance"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/reconcile.py 2>&1 | grep -E "RECONCILE-OK" >/dev/null \
  && ok "reconciliation metrics written" || bad "reconcile failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/maintenance.py 2>&1 | grep -E "MAINT-OK tables=[1-9]" >/dev/null \
  && ok "iceberg maintenance ran" || bad "maintenance failed"

step "DLQ -> quarantine"
docker exec data-platform-kafka-1 sh -c "printf 'not-json\n' | /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server localhost:9092 --topic trips.dlq >/dev/null 2>&1"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$ROOT/src:/app/src:ro" -w /app \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e UC_CATALOG=platform -e S3_ENDPOINT=http://lakehouse:9000 \
  -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD -e AWS_REGION \
  "$APPS" python src/alembic_platform/streaming/ingest/dlq_consumer.py 2>&1 | grep -E "DLQ-OK quarantined_now=[1-9]" >/dev/null \
  && ok "dead-letter event quarantined" || bad "DLQ consumer failed"

step "event apps (trips processed + alert routing)"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e KAFKA_BOOTSTRAP=kafka:9092 "$APPS" python src/alembic_platform/streaming/events/consumer.py --mode trips --seconds 20 \
  2>&1 | grep -E "EVENTAPP-TRIPS-OK vendors=[1-9]" >/dev/null \
  && ok "trip consumer published vendor counts" || bad "trip consumer failed"
docker exec data-platform-kafka-1 sh -c "/opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic trips.processed --from-beginning --max-messages 1 --timeout-ms 10000 2>/dev/null" | grep -E "vendor_id" >/dev/null \
  && ok "trips.processed carries vendor counts" || bad "trips.processed empty"

step "compute access paths (Connect, Livy, Thrift)"
$COMPOSE up -d >/dev/null 2>&1
for _ in $(seq 1 60); do curl -fsS http://127.0.0.1:8998/batches >/dev/null 2>&1 && break; sleep 2; done
curl -fsS http://127.0.0.1:8998/batches >/dev/null 2>&1 && ok "Livy server up" || bad "Livy down"
for _ in $(seq 1 60); do docker exec data-platform-spark-sts-1 bash -c 'echo > /dev/tcp/127.0.0.1/10000' 2>/dev/null && break; sleep 2; done
BEELINE=$(docker exec data-platform-spark-sts-1 /opt/spark/bin/beeline -u "jdbc:hive2://127.0.0.1:10000/kappa" -n spike -e "SELECT 40+2 AS answer;" 2>/dev/null | grep -E "42")
[ -n "$BEELINE" ] && ok "Thrift Server JDBC returns 42" || bad "Thrift JDBC failed"
STS_TABLE=$(docker exec data-platform-spark-sts-1 /opt/spark/bin/beeline -u "jdbc:hive2://127.0.0.1:10000/kappa" -n spike --outputformat=tsv2 -e "SELECT COUNT(*) FROM unity.kappa.trips;" 2>/dev/null | grep -E "^[0-9]+" | head -1)
[ -n "$STS_TABLE" ] && [ "$STS_TABLE" -gt 0 ] 2>/dev/null \
  && ok "Thrift Server reads the governed Unity table ($STS_TABLE rows)" \
  || bad "Thrift Server governed read failed"

step "notebook analytics (Jupyter -> Spark Connect -> UC)"
docker build -q -t data-platform/jupyter:latest "$ROOT/src/alembic_platform/compute/notebooks" >/dev/null 2>&1
$COMPOSE up -d >/dev/null 2>&1
$COMPOSE up -d jupyter >/dev/null 2>&1
for _ in $(seq 1 90); do docker exec data-platform-spark-connect-1 bash -c 'echo > /dev/tcp/127.0.0.1/15002' 2>/dev/null && break; sleep 2; done
# The API notebook executes metrics through the semantic API -> Kyuubi.
for _ in $(seq 1 60); do curl -fsS http://127.0.0.1:8001/health >/dev/null 2>&1 && break; sleep 2; done
for _ in $(seq 1 60); do docker exec data-platform-kyuubi-1 bash -c 'echo > /dev/tcp/127.0.0.1/10009' 2>/dev/null && break; sleep 2; done
sleep 5
NB_FAIL=0
for nb in demo:NOTEBOOK-OK 01_lakehouse_tour:NOTEBOOK-01-OK 02_platform_apis:NOTEBOOK-02-OK; do
  NAME="${nb%%:*}"; MARKER="${nb##*:}"
  timeout --kill-after=10 180 docker exec data-platform-jupyter-1 \
    jupyter nbconvert --to notebook --execute \
    "/work/examples/$NAME.ipynb" --output "/tmp/$NAME-executed.ipynb" >/dev/null 2>&1 || NB_FAIL=1
  docker exec data-platform-jupyter-1 sh -c "grep -q '$MARKER' '/tmp/$NAME-executed.ipynb'" 2>/dev/null || NB_FAIL=1
done
[ "$NB_FAIL" -eq 0 ] && ok "3 example notebooks executed (Spark Connect + platform APIs)" \
  || bad "notebook execution failed"


step "grafana dashboards (core Prometheus over serving metrics)"
$COMPOSE up -d semantic-api serving alert-bridge ontology-api >/dev/null 2>&1
$COMPOSE up -d --force-recreate grafana semantic-api >/dev/null 2>&1
for _ in $(seq 1 90); do curl -fsS http://127.0.0.1:13000/api/health >/dev/null 2>&1 && break; sleep 2; done
curl -fsS http://127.0.0.1:13000/api/health >/dev/null 2>&1 && ok "Grafana healthy" || bad "Grafana not healthy"
for _ in $(seq 1 45); do curl -fsS "http://127.0.0.1:13000/api/search?query=Trips" 2>/dev/null | grep -E "Trips" >/dev/null && break; sleep 2; done
curl -fsS "http://127.0.0.1:13000/api/search?query=Trips" 2>/dev/null | grep -E "Trips" >/dev/null \
  && ok "dashboards provisioned" || bad "dashboard not provisioned"

step "bi-temporal serving view"
for _ in $(seq 1 60); do curl -fsS http://127.0.0.1:8002/health >/dev/null 2>&1 && break; sleep 2; done
SNAP_JSON=$(curl -fsS http://127.0.0.1:8002/bitemporal/snapshots 2>/dev/null)
SNAP_COUNT=$(printf '%s' "$SNAP_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["count"])' 2>/dev/null)
[ -n "$SNAP_COUNT" ] && [ "$SNAP_COUNT" -gt 1 ] 2>/dev/null \
  && ok "Iceberg snapshot history exposed ($SNAP_COUNT commits)" || bad "snapshot history failed"
BT_JSON=$(curl -fsS --get \
  --data-urlencode "valid_from=2024-05-01T00:00:00Z" \
  --data-urlencode "valid_to=2024-05-03T00:00:00Z" \
  http://127.0.0.1:8002/bitemporal/summary 2>/dev/null)
BT_ROWS=$(printf '%s' "$BT_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["rows"])' 2>/dev/null)
[ -n "$BT_ROWS" ] && [ "$BT_ROWS" -gt 0 ] 2>/dev/null \
  && ok "valid-time query returns rows ($BT_ROWS)" || bad "valid-time query failed"
FIRST_TS=$(printf '%s' "$SNAP_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["snapshots"][0]["timestamp"])' 2>/dev/null)
OLD_ROWS=$(curl -fsS --get --data-urlencode "as_of=$FIRST_TS" \
  http://127.0.0.1:8002/bitemporal/summary 2>/dev/null \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["rows"])' 2>/dev/null)
[ -n "$OLD_ROWS" ] && [ "$OLD_ROWS" -lt "$BT_ROWS" ] 2>/dev/null \
  && ok "transaction-time as-of returns the historical state ($OLD_ROWS rows)" \
  || bad "as-of query failed ($OLD_ROWS)"
METRICS_TEXT=$(curl -fsS http://127.0.0.1:8002/metrics 2>/dev/null)
printf '%s' "$METRICS_TEXT" | grep -E "^bitemporal_current_rows [0-9]" >/dev/null \
  && printf '%s' "$METRICS_TEXT" | grep -E "^bitemporal_snapshot_total_records\{" >/dev/null \
  && ok "bi-temporal Prometheus metrics exposed" || bad "bi-temporal metrics missing"
for _ in $(seq 1 30); do
  PROM_ROWS=$(curl -fsS --get --data-urlencode 'query=bitemporal_current_rows' \
    http://127.0.0.1:9090/api/v1/query 2>/dev/null \
    | python3 -c 'import json,sys; r=json.load(sys.stdin)["data"]["result"]; print(r[0]["value"][1] if r else "")' 2>/dev/null)
  [ -n "$PROM_ROWS" ] && break
  sleep 2
done
[ -n "$PROM_ROWS" ] && ok "Prometheus scrapes bi-temporal metrics ($PROM_ROWS rows)" \
  || bad "Prometheus has no bi-temporal metrics"
for _ in $(seq 1 30); do
  curl -fsS "http://127.0.0.1:13000/api/search?query=bi-temporal" 2>/dev/null | grep -E "bi-temporal" >/dev/null && break
  sleep 2
done
curl -fsS "http://127.0.0.1:13000/api/search?query=bi-temporal" 2>/dev/null | grep -E "bi-temporal" >/dev/null \
  && ok "bi-temporal dashboard provisioned" || bad "bi-temporal dashboard missing"

step "alert bridge -> Kafka alerts"
for _ in $(seq 1 30); do curl -fsS http://127.0.0.1:8003/health >/dev/null 2>&1 && break; sleep 2; done
curl -fsS -X POST http://127.0.0.1:8003/grafana/alerts -H 'Content-Type: application/json' \
  -d '{"status":"firing","alerts":[{"labels":{"alertname":"DiskFull"}}]}' >/dev/null 2>&1
sleep 3
docker exec data-platform-kafka-1 sh -c "/opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic alerts --from-beginning --timeout-ms 8000 2>/dev/null" | grep -E "DiskFull" >/dev/null \
  && ok "webhook alert published to Kafka" || bad "alert bridge failed"
PROVISIONED=$(curl -fsS http://127.0.0.1:13000/api/v1/provisioning/alert-rules 2>/dev/null)
printf '%s' "$PROVISIONED" | grep -E "platform-alert-bridge-probe" >/dev/null \
  && ok "Grafana alert bridge probe rule provisioned" \
  || bad "Grafana alert bridge probe rule missing"
GRAFANA_FIRING=0
for _ in $(seq 1 40); do
  if curl -fsS http://127.0.0.1:13000/api/alertmanager/grafana/api/v2/alerts 2>/dev/null | grep -E "Platform alert bridge probe" >/dev/null; then
    GRAFANA_FIRING=1
    break
  fi
  sleep 3
done
[ "$GRAFANA_FIRING" = 1 ] \
  && ok "Grafana alert rule is firing" \
  || bad "Grafana alert rule did not fire"
GRAFANA_KAFKA=0
for _ in 1 2 3 4 5; do
  if docker exec data-platform-kafka-1 sh -c "/opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic alerts --from-beginning --timeout-ms 8000 2>/dev/null" | grep -E "Platform alert bridge probe" >/dev/null; then
    GRAFANA_KAFKA=1
    break
  fi
  sleep 2
done
[ "$GRAFANA_KAFKA" = 1 ] \
  && ok "Grafana alert webhook reached the bridge and Kafka alerts" \
  || bad "Grafana alert webhook did not reach Kafka"

step "ontology graph store + agents"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" \
  -v "$ROOT/data/ontology:/data" -w /app \
  -e MODELS_DIR=/app/src/alembic_platform/semantics/models -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/serving.token \
  -e ONTOLOGY_DB=/data/ontology.db "$APPS" python src/alembic_platform/semantics/ontology/build.py 2>&1 | grep -E "ONTOLOGY-OK" >/dev/null \
  && ok "ontology graph built" || bad "ontology build failed"
docker rm -f verify-gateway >/dev/null 2>&1
docker run $TOKEN_MOUNT $TOKEN_ENV -d --name verify-gateway --network data-platform_default \
  -v "$ROOT/src:/app/src:ro" -w /app "$APPS" python src/alembic_platform/agents/gateway_stub.py >/dev/null 2>&1
sleep 2
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e MODEL_GATEWAY_URL=http://verify-gateway:8080 "$APPS" python src/alembic_platform/agents/llm_client.py 2>&1 | grep -E "LLMCLIENT-OK|LLMCLIENT-CHAT-OK" >/dev/null \
  && ok "Model Gateway contract client works" || bad "LLM client failed"
for _ in $(seq 1 30); do curl -fsS http://127.0.0.1:8001/health >/dev/null 2>&1 && break; sleep 2; done
for _ in $(seq 1 30); do curl -fsS http://127.0.0.1:8087/health >/dev/null 2>&1 && break; sleep 2; done
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e DOCS_MCP_URL=http://docs-mcp:8087/mcp "$APPS" python src/alembic_platform/agents/docs_mcp.py --brief 2>&1 | grep -E "DOCS-MCP-OK" >/dev/null \
  && ok "agent tools ground in the documentation MCP" || bad "docs MCP grounding failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e SEMANTIC_URL=http://semantic-api:8000 -e ONTOLOGY_URL=http://ontology-api:8004 \
  -e SERVING_URL=http://serving:8002 -e DOCS_MCP_URL=http://docs-mcp:8087/mcp \
  "$APPS" python src/alembic_platform/agents/tools.py 2>&1 | grep -E "TOOLS-OK" >/dev/null \
  && ok "agent data tools resolve catalog/metrics/ontology/serving" || bad "agent tools failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e AGENT_UC_TOKEN_FILE=/tokens/agents.token -e DOCS_MCP_URL=http://docs-mcp:8087/mcp \
  -e SPARK_CONNECT_URL=sc://spark-connect:15002 \
  "$APPS" python src/alembic_platform/agents/tools.py --sql "SELECT COUNT(*) AS n FROM unity.kappa.trips" 2>&1 | grep -E "TOOLS-SPARK-SQL-OK" >/dev/null \
  && ok "agent read-only Spark SQL query succeeds with svc-agents" || bad "agent Spark SQL query failed"
REJECT_OUTPUT=$(docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e AGENT_UC_TOKEN_FILE=/tokens/agents.token -e DOCS_MCP_URL=http://docs-mcp:8087/mcp \
  -e SPARK_CONNECT_URL=sc://spark-connect:15002 \
  "$APPS" python src/alembic_platform/agents/tools.py --sql "DROP TABLE unity.kappa.trips" 2>&1 || true)
if grep -q "TOOLS-SPARK-SQL-FAILED" <<<"$REJECT_OUTPUT"; then
  ok "agent Spark SQL rejects mutating statements"
else
  bad "agent Spark SQL accepted a mutating statement"
fi
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e SEMANTIC_URL=http://semantic-api:8000 -e KAFKA_BOOTSTRAP=kafka:9092 \
  "$APPS" python src/alembic_platform/agents/monitor.py --out /tmp/monitor-report.json 2>&1 | grep -E "AGENT-OK" >/dev/null \
  && ok "monitor published findings" || bad "monitor failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e AGENT_UC_TOKEN_FILE=/tokens/agents.token -e KAFKA_BOOTSTRAP=kafka:9092 \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e S3_ENDPOINT=http://lakehouse:9000 -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD \
  -e AWS_REGION "$APPS" python src/alembic_platform/agents/evaluate.py --incident INC-HEALTHY-01 \
  --out /tmp/agent-evaluation.json 2>&1 | grep -E "EVAL-OK" >/dev/null \
  && ok "evaluation consumes alerts findings and reads UC telemetry" || bad "agent evaluation failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" \
  -v "$ROOT/data/ontology:/data" -w /app \
  -e MODELS_DIR=/app/src/alembic_platform/semantics/models -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/serving.token \
  -e ONTOLOGY_DB=/data/ontology.db "$APPS" python src/alembic_platform/semantics/ontology/build.py 2>&1 | grep -E "ONTOLOGY-OK" >/dev/null \
  && ok "ontology graph built" || bad "ontology build failed"
docker rm -f verify-gateway >/dev/null 2>&1

step "gold exports + Kyuubi JDBC (governed path)"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e UC_CATALOG=platform -e S3_ENDPOINT=http://lakehouse:9000 \
  -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD -e AWS_REGION \
  "$APPS" python src/alembic_platform/compute/pipelines/exports.py 2>&1 | grep -E "EXPORTS-OK rows=[1-9]" >/dev/null \
  && ok "exports.trips_by_vendor published" || bad "exports publisher failed"
$COMPOSE up -d kyuubi >/dev/null 2>&1
for _ in $(seq 1 60); do
  docker exec data-platform-kyuubi-1 bash -c 'echo > /dev/tcp/127.0.0.1/10009' 2>/dev/null && break
  sleep 2
done
KAPPA=$(docker exec data-platform-kyuubi-1 /opt/spark/bin/beeline \
  -u "jdbc:hive2://127.0.0.1:10009/;user=anonymous" --outputformat=tsv2 \
  -e "SELECT COUNT(*) AS n FROM unity.kappa.trips;" 2>/dev/null | grep -E "^[0-9]+" | head -1)
[ -n "$KAPPA" ] && [ "$KAPPA" -gt 0 ] 2>/dev/null \
  && ok "Kyuubi JDBC reads the governed managed table ($KAPPA rows)" \
  || bad "Kyuubi managed read failed"
EXPORTED=$(docker exec data-platform-kyuubi-1 /opt/spark/bin/beeline \
  -u "jdbc:hive2://127.0.0.1:10009/;user=anonymous" --outputformat=tsv2 \
  -e "SELECT COUNT(*) FROM unity.exports.trips_by_vendor;" 2>/dev/null | grep -E "^[0-9]+" | head -1)
[ -n "$EXPORTED" ] && [ "$EXPORTED" -ge 2 ] 2>/dev/null && ok "Kyuubi JDBC reads the BI export ($EXPORTED vendors)" \
  || bad "Kyuubi export read failed ($EXPORTED)"
FLINK_SQL=$(timeout 180 docker exec data-platform-kyuubi-1 \
  /opt/kyuubi/apache-kyuubi-1.9.0-bin/bin/beeline \
  -u "jdbc:hive2://127.0.0.1:10009/default;user=anonymous;?kyuubi.engine.type=FLINK_SQL" \
  -e "SELECT 40+2 AS answer;" 2>&1)
if printf '%s' "$FLINK_SQL" | grep -E '\| 42' >/dev/null; then
  ok "Kyuubi FLINK_SQL engine executes on the experimental Flink front"
else
  bad "Kyuubi FLINK_SQL engine failed"
  printf '%s\n' "$FLINK_SQL" | tail -5
fi
SPARK_METRIC=$(curl -fsS -X POST 'http://127.0.0.1:8001/metrics/revenue/query?engine=spark-thrift' 2>/dev/null)
if printf '%s' "$SPARK_METRIC" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d.get("engine") == "spark-thrift"; assert d.get("rows") and d["rows"][0][0] is not None' 2>/dev/null; then
  ok "semantic API executes metric via Spark Thrift (alternative path)"
else
  bad "semantic Spark Thrift metric query failed"
  printf '%s\n' "$SPARK_METRIC" | tail -2
fi

step "Flink kappa -> three-way reconciliation"
$COMPOSE up -d flink-jobmanager flink-taskmanager >/dev/null 2>&1
for _ in $(seq 1 45); do curl -fsS http://127.0.0.1:8081/overview >/dev/null 2>&1 && break; sleep 2; done
docker exec -e "UC_TOKEN=$UC_TOKEN" data-platform-flink-jobmanager-1 bash -c \
  'sed -e "s|\${LAKEHOUSE_ROOT_USER}|$LAKEHOUSE_ROOT_USER|g" -e "s|\${LAKEHOUSE_ROOT_PASSWORD}|$LAKEHOUSE_ROOT_PASSWORD|g" -e "s|\${UC_TOKEN}|$UC_TOKEN|g" /opt/jobs/kappa_flink.sql.template > /tmp/kappa_flink.sql' >/dev/null 2>&1
docker exec data-platform-flink-jobmanager-1 /opt/flink/bin/sql-client.sh -f /tmp/kappa_flink.sql >/tmp/flink-submit.log 2>&1
JOB_ID=$(grep -oE 'Job ID: [0-9a-f]+' /tmp/flink-submit.log | tail -1 | awk '{print $3}')
if [ -n "$JOB_ID" ]; then
  for _ in $(seq 1 90); do
    STATE=$(curl -fsS "http://127.0.0.1:8081/jobs/$JOB_ID" 2>/dev/null | python3 -c "import json,sys; print(json.load(sys.stdin).get('state',''))" 2>/dev/null)
    [ "$STATE" = "FINISHED" ] && break
    [ "$STATE" = "FAILED" ] && break
    sleep 2
  done
else
  STATE="submit-failed"
fi
[ "$STATE" = "FINISHED" ] && ok "Flink kappa job finished" || bad "Flink kappa job: ${STATE:-none}"
FLINK_ROWS=$(docker exec data-platform-kyuubi-1 /opt/spark/bin/beeline \
  -u "jdbc:hive2://127.0.0.1:10009/;user=anonymous" --outputformat=tsv2 \
  -e "SELECT COUNT(*) FROM unity.kappa_flink.trips;" 2>/dev/null | grep -E "^[0-9]+" | head -1)
[ -n "$FLINK_ROWS" ] && [ "$FLINK_ROWS" -gt 0 ] 2>/dev/null \
  && ok "kappa_flink.trips rows ($FLINK_ROWS)" || bad "kappa_flink read failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/reconcile.py 2>&1 | grep -E "RECONCILE-OK .*flink=[0-9]" >/dev/null \
  && ok "three-way reconciliation includes flink" || bad "three-way reconcile failed"

step "OpenLineage lineage (Spark -> Marquez)"
$COMPOSE up -d marquez-db marquez marquez-web >/dev/null 2>&1
for _ in $(seq 1 60); do curl -fsS http://127.0.0.1:15001/healthcheck >/dev/null 2>&1 && break; sleep 2; done
curl -fsS http://127.0.0.1:15001/healthcheck >/dev/null 2>&1 \
  && ok "Marquez API healthy" || bad "Marquez API down"
curl -fsS http://127.0.0.1:13003/healthcheck 2>/dev/null | grep -q "OK" \
  && ok "Marquez web UI healthy" || bad "Marquez web UI down"
LINEAGE_PROBE=$(docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -e UC_TOKEN_FILE=/tokens/serving.token \
  "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS,/opt/jars/openlineage-spark_2.13-1.56.0.jar" \
  --conf spark.extraListeners=io.openlineage.spark.agent.OpenLineageSparkListener \
  --conf spark.openlineage.transport.type=http \
  --conf spark.openlineage.transport.url=http://marquez:5000 \
  --conf spark.openlineage.namespace=data-platform \
  /opt/pipelines/lineage_probe.py 2>&1)
printf '%s' "$LINEAGE_PROBE" | grep -E "LINEAGE-PROBE-OK vendors=[1-9]" >/dev/null \
  && ok "Spark job emitted OpenLineage events" || bad "Spark OpenLineage probe failed"
LINEAGE_STORED=0
for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:15000/api/v1/namespaces/data-platform/jobs 2>/dev/null | python3 -c '
import json, sys
jobs = json.load(sys.stdin).get("jobs", [])
mine = [j for j in jobs if j["name"].startswith("dp_tlc_lineage_probe")]
assert any(j["name"] == "dp_tlc_lineage_probe" and j["latestRun"]["state"] == "COMPLETED" for j in mine)
assert any(j["latestRun"]["state"] == "COMPLETED" and j["outputs"] for j in mine)
' 2>/dev/null; then
    LINEAGE_STORED=1
    break
  fi
  sleep 2
done
[ "$LINEAGE_STORED" = 1 ] \
  && ok "Marquez stores the completed run with dataset lineage" \
  || bad "Marquez lineage run not found"

step "Supabase application backend"
$COMPOSE up -d supabase-db-init supabase-db supabase-auth supabase-rest supabase-meta \
  supabase-studio supabase-imgproxy supabase-storage supabase-realtime \
  supabase-functions supabase-supavisor supabase-gateway >/dev/null 2>&1
for _ in $(seq 1 90); do
  curl -fsS -H "apikey: ${SUPABASE_ANON_KEY}" http://127.0.0.1:54321/auth/v1/health >/dev/null 2>&1 && break
  sleep 2
done
AUTH_HEALTH=$(curl -fsS -H "apikey: ${SUPABASE_ANON_KEY}" http://127.0.0.1:54321/auth/v1/health 2>/dev/null)
printf '%s' "$AUTH_HEALTH" | grep -q "GoTrue" \
  && ok "Supabase gateway and Auth healthy" || bad "Supabase Auth health failed"
for _ in $(seq 1 60); do
  REST_STATUS=$(curl -sS -o /dev/null -w '%{http_code}' \
    -H "apikey: ${SUPABASE_ANON_KEY}" -H "Authorization: Bearer ${SUPABASE_ANON_KEY}" \
    http://127.0.0.1:54321/rest/v1/platform_tables 2>/dev/null)
  [ "$REST_STATUS" = "200" ] && break
  sleep 2
done
SYNC_OUT=$(docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$ROOT/src:/app/src:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog \
  -e UC_TOKEN_FILE=/tokens/serving.token \
  -e SUPABASE_URL=http://supabase-gateway:8000 \
  -e SUPABASE_SERVICE_ROLE_KEY="${SUPABASE_SERVICE_ROLE_KEY}" \
  "$APPS" python src/alembic_platform/serving/supabase/sync_catalog.py 2>&1)
printf '%s' "$SYNC_OUT" | grep -E "SUPABASE-SYNC-OK tables=[1-9]" >/dev/null \
  && ok "Unity Catalog inventory mirrored into Supabase" || bad "Supabase catalog mirror failed"
MIRROR_JSON=$(curl -fsS -H "apikey: ${SUPABASE_ANON_KEY}" -H "Authorization: Bearer ${SUPABASE_ANON_KEY}" \
  "http://127.0.0.1:54321/rest/v1/platform_tables?full_name=eq.platform.kappa.trips" 2>/dev/null)
if printf '%s' "$MIRROR_JSON" | python3 -c '
import json, sys
rows = json.load(sys.stdin)
assert len(rows) == 1 and rows[0]["full_name"] == "platform.kappa.trips"
' 2>/dev/null; then
  ok "PostgREST serves the governed catalog mirror to anon clients"
else
  bad "PostgREST catalog mirror read failed"
fi
SIGNUP_EMAIL="verify-$(date +%s)-$$@data-platform.local"
SIGNUP_JSON=$(curl -fsS -X POST http://127.0.0.1:54321/auth/v1/signup \
  -H 'Content-Type: application/json' -H "apikey: ${SUPABASE_ANON_KEY}" \
  -d "{\"email\":\"${SIGNUP_EMAIL}\",\"password\":\"verify-password-123\"}" 2>/dev/null)
if printf '%s' "$SIGNUP_JSON" | python3 -c '
import json, sys
data = json.load(sys.stdin)
assert data.get("access_token")
assert data.get("user", {}).get("email", "").startswith("verify-")
' 2>/dev/null; then
  ok "Supabase Auth signup issues an authenticated session"
else
  bad "Supabase Auth signup failed"
fi
STUDIO_AUTH_CODE=$(curl -sS -o /dev/null -w '%{http_code}' \
  -u "${SUPABASE_DASHBOARD_USERNAME}:${SUPABASE_DASHBOARD_PASSWORD}" \
  http://127.0.0.1:54321/ 2>/dev/null)
STUDIO_ANON_CODE=$(curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:54321/ 2>/dev/null)
STUDIO_DIRECT_CODE=$(curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:13004/api/platform/profile 2>/dev/null)
{ [ "$STUDIO_AUTH_CODE" = "307" ] || [ "$STUDIO_AUTH_CODE" = "200" ]; } \
  && [ "$STUDIO_ANON_CODE" = "401" ] && [ "$STUDIO_DIRECT_CODE" = "200" ] \
  && ok "Supabase Studio serves directly and gateway enforces basic auth" \
  || bad "Supabase Studio check (auth=$STUDIO_AUTH_CODE anon=$STUDIO_ANON_CODE direct=$STUDIO_DIRECT_CODE)"
STORAGE_BUCKET=platform-verify
curl -sS -o /dev/null -X POST http://127.0.0.1:54321/storage/v1/bucket \
  -H 'Content-Type: application/json' \
  -H "apikey: ${SUPABASE_SERVICE_ROLE_KEY}" -H "Authorization: Bearer ${SUPABASE_SERVICE_ROLE_KEY}" \
  -d "{\"id\":\"${STORAGE_BUCKET}\",\"name\":\"${STORAGE_BUCKET}\",\"public\":false}" >/dev/null 2>&1 || true
STORAGE_OBJECT="verify-$(date +%s)-$$.txt"
printf 'hello supabase storage\n' > /tmp/supabase-verify-object.txt
STORAGE_UPLOAD_CODE=$(curl -sS -o /dev/null -w '%{http_code}' -X POST \
  "http://127.0.0.1:54321/storage/v1/object/${STORAGE_BUCKET}/${STORAGE_OBJECT}" \
  -H "apikey: ${SUPABASE_SERVICE_ROLE_KEY}" -H "Authorization: Bearer ${SUPABASE_SERVICE_ROLE_KEY}" \
  -H 'Content-Type: text/plain' --data-binary @/tmp/supabase-verify-object.txt 2>/dev/null)
STORAGE_BODY=$(curl -fsS \
  "http://127.0.0.1:54321/storage/v1/object/${STORAGE_BUCKET}/${STORAGE_OBJECT}" \
  -H "apikey: ${SUPABASE_SERVICE_ROLE_KEY}" -H "Authorization: Bearer ${SUPABASE_SERVICE_ROLE_KEY}" 2>/dev/null)
[ "$STORAGE_UPLOAD_CODE" = "200" ] && printf '%s' "$STORAGE_BODY" | grep -q "hello supabase storage" \
  && ok "Supabase Storage uploads and downloads an object" \
  || bad "Supabase Storage check failed (upload=$STORAGE_UPLOAD_CODE)"
FUNCTION_JSON=$(curl -fsS -H "apikey: ${SUPABASE_ANON_KEY}" -H "Authorization: Bearer ${SUPABASE_ANON_KEY}" \
  http://127.0.0.1:54321/functions/v1/hello 2>/dev/null)
printf '%s' "$FUNCTION_JSON" | grep -q "Hello from Edge Functions" \
  && ok "Supabase Edge Function dispatched through gateway" \
  || bad "Supabase Edge Function failed"
REALTIME_HEALTH=$(docker exec data-platform-supabase-realtime-1 sh -c \
  "curl -fsS -H 'Authorization: Bearer ${SUPABASE_ANON_KEY}' http://localhost:4000/api/tenants/realtime-dev/health" 2>/dev/null)
printf '%s' "$REALTIME_HEALTH" | grep -q '"healthy":true' \
  && ok "Supabase Realtime reports healthy tenant" || bad "Supabase Realtime health failed"
POOL_RESULT=$(docker run --rm --network data-platform_default postgres:16.9 psql \
  "postgresql://pgbouncer.data-platform:${SUPABASE_DB_PASSWORD}@supabase-supavisor:5432/postgres?sslmode=disable" \
  -tAc 'SELECT 1' 2>/dev/null | tr -d '[:space:]')
[ "$POOL_RESULT" = "1" ] \
  && ok "Supavisor pools authenticated PostgreSQL connections" \
  || bad "Supavisor connection failed"

step "BaaS web app (Supabase Auth/REST/Edge client)"
docker build -q -t data-platform/webapp:latest "$ROOT/src/alembic_platform/serving/webapp" >/dev/null 2>&1
$COMPOSE up -d --force-recreate webapp >/dev/null 2>&1
for _ in $(seq 1 45); do curl -fsS http://127.0.0.1:13005/ >/dev/null 2>&1 && break; sleep 2; done
WEBAPP_HTML=$(curl -fsS http://127.0.0.1:13005/ 2>/dev/null)
if printf '%s' "$WEBAPP_HTML" | grep -q 'BaaS Web App' \
  && printf '%s' "$WEBAPP_HTML" | grep -q 'id="signup-form"' \
  && printf '%s' "$WEBAPP_HTML" | grep -q 'id="catalog-body"'; then
  ok "BaaS web app page serves"
else
  bad "BaaS web app page failed"
fi
WEBAPP_CONFIG=$(curl -fsS http://127.0.0.1:13005/config.js 2>/dev/null)
if printf '%s' "$WEBAPP_CONFIG" | grep -F "${SUPABASE_PUBLIC_URL:-http://127.0.0.1:54321}" >/dev/null \
  && printf '%s' "$WEBAPP_CONFIG" | grep -F "$SUPABASE_ANON_KEY" >/dev/null; then
  ok "runtime Supabase config injected into web app"
else
  bad "web app config injection failed"
fi
WEBAPP_SMOKE=$(docker run --rm --network data-platform_default \
  -v "$ROOT/src/alembic_platform/serving/webapp:/app:ro" -w /app \
  -e SUPABASE_URL=http://supabase-gateway:8000 \
  -e SUPABASE_ANON_KEY="${SUPABASE_ANON_KEY}" \
  node:22-slim node smoke.mjs 2>&1)
if printf '%s' "$WEBAPP_SMOKE" | grep -E "WEBAPP-SMOKE-OK tables=[1-9]" >/dev/null; then
  ok "frontend client signup/signin/catalog/Edge Function flow"
else
  bad "web app smoke test failed"
  printf '%s\n' "$WEBAPP_SMOKE" | tail -5
fi

step "platform portal (landing + config registry)"
$COMPOSE up -d portal chaos-api ontology-api dagster dagster-daemon >/dev/null 2>&1
PORTAL_UP=0
for _ in $(seq 1 30); do
  curl -fsS http://127.0.0.1:8005/api/overview >/dev/null 2>&1 && { PORTAL_UP=1; break; }
  sleep 2
done
for _ in $(seq 1 30); do
  curl -fsS http://127.0.0.1:8010/health >/dev/null 2>&1 && break
  sleep 2
done
for _ in $(seq 1 30); do
  curl -fsS http://127.0.0.1:13002/server_info >/dev/null 2>&1 && break
  sleep 2
done
[ "$PORTAL_UP" = 1 ] && ok "portal API reachable" || bad "portal API unreachable"
DOCS_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("Documentation site",""))' 2>/dev/null)
[ "$DOCS_LINK" = "http://127.0.0.1:8086" ] \
  && ok "portal links to the documentation site" || bad "portal docs link ($DOCS_LINK)"
CUBE_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("Cube semantic API",""))' 2>/dev/null)
TRINO_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("Trino query UI",""))' 2>/dev/null)
DAGSTER_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("Dagster orchestration",""))' 2>/dev/null)
METABASE_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("Metabase BI",""))' 2>/dev/null)
LINEAGE_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("OpenLineage lineage UI",""))' 2>/dev/null)
SUPABASE_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("Supabase Studio",""))' 2>/dev/null)
WEBAPP_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("BaaS web app",""))' 2>/dev/null)
[ "$CUBE_LINK" = "http://127.0.0.1:14000" ] \
  && ok "portal links to Cube" || bad "portal Cube link ($CUBE_LINK)"
[ "$TRINO_LINK" = "http://127.0.0.1:8085" ] \
  && ok "portal links to Trino" || bad "portal Trino link ($TRINO_LINK)"
[ "$DAGSTER_LINK" = "http://127.0.0.1:13002" ] \
  && ok "portal links to Dagster" || bad "portal Dagster link ($DAGSTER_LINK)"
[ "$METABASE_LINK" = "http://127.0.0.1:13001" ] \
  && ok "portal links to Metabase" || bad "portal Metabase link ($METABASE_LINK)"
[ "$LINEAGE_LINK" = "http://127.0.0.1:13003" ] \
  && ok "portal links to the OpenLineage UI" || bad "portal lineage link ($LINEAGE_LINK)"
[ "$SUPABASE_LINK" = "http://127.0.0.1:54321" ] \
  && ok "portal links to Supabase Studio" || bad "portal Supabase link ($SUPABASE_LINK)"
[ "$WEBAPP_LINK" = "http://127.0.0.1:13005" ] \
  && ok "portal links to the BaaS web app" || bad "portal web app link ($WEBAPP_LINK)"
FORGEJO_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("Forgejo repositories",""))' 2>/dev/null)
WOODPECKER_LINK=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["links"].get("Woodpecker pipelines",""))' 2>/dev/null)
[ "$FORGEJO_LINK" = "http://forgejo.localhost:13030" ] && ok "portal links to Forgejo repositories" || bad "portal Forgejo link ($FORGEJO_LINK)"
[ "$WOODPECKER_LINK" = "http://127.0.0.1:13032" ] && ok "portal links to Woodpecker pipelines" || bad "portal Woodpecker link ($WOODPECKER_LINK)"
GIT_CI_OVERVIEW=$(curl -sS -o /dev/null -w "%{http_code}" http://127.0.0.1:8005/git 2>/dev/null)
[ "$GIT_CI_OVERVIEW" = "200" ] && ok "portal Git/CI overview UI serves" || bad "portal Git/CI overview ($GIT_CI_OVERVIEW)"
GIT_CI_JSON=$(curl -fsS http://127.0.0.1:8005/api/git 2>/dev/null)
printf '%s' "$GIT_CI_JSON" | python3 -c '
import json, sys
d = json.load(sys.stdin)
assert d["links"]["forgejo"] == "http://forgejo.localhost:13030"
assert d["links"]["woodpecker"] == "http://127.0.0.1:13032"
assert "forgejo" in d and "woodpecker" in d
assert "change-me-forgejo-admin" not in json.dumps(d)
' 2>/dev/null && ok "portal Git/CI JSON redacts credentials and exposes links" || bad "portal Git/CI JSON regression"
LANDING=$(curl -sS -o /dev/null -w "%{http_code}" http://127.0.0.1:8005/ 2>/dev/null)
[ "$LANDING" = "200" ] && ok "landing page renders" || bad "landing page ($LANDING)"
LANDING_HTML=$(curl -fsS http://127.0.0.1:8005/ 2>/dev/null)
GALLERY_JSON=$(curl -fsS http://127.0.0.1:8005/api/gallery 2>/dev/null)
GALLERY_N=$(printf '%s' "$GALLERY_JSON" | python3 -c 'import json,sys; print(len(json.load(sys.stdin).get("tiles", [])))' 2>/dev/null)
CONTAINERS_N=$(curl -fsS http://127.0.0.1:8005/api/overview 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["containers"])' 2>/dev/null)
[ -n "$GALLERY_N" ] && [ "$GALLERY_N" = "$CONTAINERS_N" ] \
  && ok "gallery has one tile per container ($GALLERY_N)" || bad "gallery tiles ($GALLERY_N) != containers ($CONTAINERS_N)"
printf '%s' "$GALLERY_JSON" | python3 -c '
import json, sys
tiles = json.load(sys.stdin).get("tiles", [])
assert tiles and all(t.get("summary") and t.get("description") and t.get("icon_url") for t in tiles)
' 2>/dev/null && ok "every tile carries an icon and role summary" || bad "gallery tile content incomplete"
TILE_HTML_N=$(printf '%s' "$LANDING_HTML" | grep -o '<button class="tile' | wc -l)
[ "$TILE_HTML_N" = "$GALLERY_N" ] && ok "landing renders a flip tile per container" || bad "landing tile count ($TILE_HTML_N)"
printf '%s' "$LANDING_HTML" | grep -E 'rotateY\(180deg\)' >/dev/null \
  && printf '%s' "$LANDING_HTML" | grep -E 'prefers-reduced-motion' >/dev/null \
  && ok "flip animation + reduced-motion fallback present" || bad "flip CSS missing"
MISSING_ICONS=$(printf '%s' "$GALLERY_JSON" | python3 -c 'import json,sys; [print(t["icon_url"]) for t in json.load(sys.stdin)["tiles"]]' 2>/dev/null | sort -u | while read -r url; do curl -fsS -o /dev/null "http://127.0.0.1:8005$url" || echo "$url"; done)
[ -z "$MISSING_ICONS" ] && ok "all gallery icons served" || bad "missing icons: $MISSING_ICONS"
printf '%s' "$GALLERY_JSON" | python3 -c '
import json, sys
tiles = json.load(sys.stdin).get("tiles", [])
by_id = {t["id"]: t["icon_url"] for t in tiles}
expected = {
  "SYS-DATA-PLATFORM.CNT-LAKEHOUSE": "/static/icons/iceberg.svg",
  "SYS-DATA-PLATFORM.CNT-KAFKA": "/static/icons/apachekafka.svg",
  "SYS-DATA-PLATFORM.CNT-TRINO": "/static/icons/trino.svg",
  "SYS-DATA-PLATFORM.CNT-PORTAINER": "/static/icons/portainer.svg",
  "SYS-DATA-PLATFORM.CNT-KEYVAULT": "/static/icons/keyvault.svg",
  "SYS-DATA-PLATFORM.CNT-SOURCECONTROL": "/static/icons/forgejo.svg",
  "SYS-DATA-PLATFORM.CNT-CICD": "/static/icons/woodpecker.svg",
  "SYS-DATA-PLATFORM.CNT-DEPLOYMENT": "/static/icons/deployment.svg",
}
assert len(tiles) == len(by_id)
assert len({t["icon_url"] for t in tiles}) >= 20
assert all(by_id.get(k) == v for k, v in expected.items())
assert all(t["icon_url"].startswith("/static/icons/") for t in tiles)
' 2>/dev/null && ok "gallery uses technology-specific icons (not one shared logo)" || bad "gallery icon mapping regression"
printf '%s' "$LANDING_HTML" | grep -q 'src="/static/alembic-logo.png"' \
  && printf '%s' "$LANDING_HTML" | grep -q 'href="/static/alembic-logo.png"' \
  && curl -fsS -o /dev/null http://127.0.0.1:8005/static/alembic-logo.png \
  && ok "portal header/favicon use the Alembic platform logo" || bad "platform logo header/favicon missing"
CONFIG_JSON=$(curl -fsS http://127.0.0.1:8005/api/config 2>/dev/null)
printf '%s' "$CONFIG_JSON" | python3 -c '
import json, re, sys
d = json.load(sys.stdin)
pat = re.compile(r"(PASSWORD|SECRET|TOKEN|CREDENTIAL|ACCESS_KEY|PRIVATE_KEY)", re.I)
exposed = [k for s in d.get("services", []) for k in s.get("environment_keys", []) if pat.search(k)]
redacted = all(v == "<redacted:secret>" for s in d.get("services", []) for v in s.get("secret_keys", []))
sys.exit(0 if not exposed and redacted else 1)
' && ok "config registry serves with secret names redacted" || bad "config registry redaction failed"
if [ -n "${LAKEHOUSE_ROOT_PASSWORD:-}" ] && printf '%s' "$CONFIG_JSON" | grep -F "$LAKEHOUSE_ROOT_PASSWORD" >/dev/null; then
  bad "secret value leaked into the registry"
else
  ok "no secret values in the registry"
fi

step "portal control plane (Dex/RBAC) + chaos API"
OPERATOR_TOKEN=$(dex_token svc-platform "${DEX_PLATFORM_CLIENT_SECRET:-}")
VIEWER_TOKEN=$(dex_token svc-serving "${DEX_SERVING_CLIENT_SECRET:-}")
CP_ANON=$(curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:8005/api/control/status 2>/dev/null)
[ "$CP_ANON" = "401" ] && ok "control plane rejects anonymous status (401)" || bad "anonymous control status was $CP_ANON"
CP_VIEWER_CODE=$(curl -sS -o /dev/null -w '%{http_code}' \
  http://127.0.0.1:8005/api/control/status \
  -H "Authorization: Bearer ${VIEWER_TOKEN:-}" 2>/dev/null)
CP_VIEWER_ROLE=$(curl -fsS http://127.0.0.1:8005/api/control/status \
  -H "Authorization: Bearer ${VIEWER_TOKEN:-}" 2>/dev/null \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("principal",{}).get("role",""))' 2>/dev/null)
[ "$CP_VIEWER_CODE" = "200" ] && [ "$CP_VIEWER_ROLE" = "viewer" ] \
  && ok "viewer token can read control-plane status" \
  || bad "viewer control status code=$CP_VIEWER_CODE role=$CP_VIEWER_ROLE"
CP_VIEWER_POST=$(curl -sS -o /dev/null -w '%{http_code}' -X POST \
  http://127.0.0.1:8005/api/control/jobs/export_job \
  -H "Authorization: Bearer ${VIEWER_TOKEN:-}" 2>/dev/null)
[ "$CP_VIEWER_POST" = "403" ] \
  && ok "viewer token is denied control-plane mutations (403)" \
  || bad "viewer mutation status was $CP_VIEWER_POST"
CHAOS_ANON=$(curl -sS -o /dev/null -w '%{http_code}' -X POST \
  http://127.0.0.1:8010/drills/uc 2>/dev/null)
CHAOS_VIEWER=$(curl -sS -o /dev/null -w '%{http_code}' -X POST \
  http://127.0.0.1:8010/drills/uc \
  -H "Authorization: Bearer ${VIEWER_TOKEN:-}" 2>/dev/null)
[ "$CHAOS_ANON" = "401" ] && [ "$CHAOS_VIEWER" = "403" ] \
  && ok "chaos API enforces Dex/RBAC directly" \
  || bad "chaos API auth statuses anon=$CHAOS_ANON viewer=$CHAOS_VIEWER"

CP_JOB=$(curl -fsS -X POST http://127.0.0.1:8005/api/control/jobs/export_job \
  -H "Authorization: Bearer ${OPERATOR_TOKEN:-}" 2>/dev/null)
CP_RUN_ID=$(printf '%s' "$CP_JOB" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("run_id","") or "")' 2>/dev/null)
[ -n "$CP_RUN_ID" ] \
  && ok "operator token launches an allow-listed Dagster job ($CP_RUN_ID)" \
  || bad "control-plane job launch failed: $CP_JOB"
CP_JOB_STATUS=""
for _ in $(seq 1 30); do
  CP_JOB_STATUS=$(curl -fsS -X POST http://127.0.0.1:13002/graphql \
    -H 'Content-Type: application/json' \
    -d "{\"query\":\"{ runOrError(runId: \\\"$CP_RUN_ID\\\") { __typename ... on Run { status } } }\"}" \
    2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin).get("data",{}).get("runOrError",{}).get("status",""))' 2>/dev/null)
  [ "$CP_JOB_STATUS" = "SUCCESS" ] && break
  sleep 2
done
[ "$CP_JOB_STATUS" = "SUCCESS" ] \
  && ok "control-plane launched job completed successfully" \
  || bad "control-plane launched job status was $CP_JOB_STATUS"

CP_DRILL=$(curl -fsS -X POST http://127.0.0.1:8005/api/control/drills/dagster \
  -H "Authorization: Bearer ${OPERATOR_TOKEN:-}" 2>/dev/null)
CP_DRILL_ID=$(printf '%s' "$CP_DRILL" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("id","") or "")' 2>/dev/null)
CP_DRILL_STATUS=""
for _ in $(seq 1 90); do
  [ -n "$CP_DRILL_ID" ] || break
  CP_DRILL_STATUS=$(curl -fsS "http://127.0.0.1:8005/api/control/drills/runs/$CP_DRILL_ID" \
    -H "Authorization: Bearer ${OPERATOR_TOKEN:-}" 2>/dev/null \
    | python3 -c 'import json,sys; print(json.load(sys.stdin).get("status",""))' 2>/dev/null)
  [ "$CP_DRILL_STATUS" = "passed" ] || [ "$CP_DRILL_STATUS" = "failed" ] && break
  sleep 2
done
[ "$CP_DRILL_STATUS" = "passed" ] \
  && ok "control plane ran the Dagster recovery drill through chaos API" \
  || bad "control-plane drill failed (id=$CP_DRILL_ID status=$CP_DRILL_STATUS)"
CP_SERVICES=$(curl -fsS http://127.0.0.1:8005/api/control/services \
  -H "Authorization: Bearer ${VIEWER_TOKEN:-}" 2>/dev/null \
  | python3 -c 'import json,sys; print(len(json.load(sys.stdin).get("services", [])))' 2>/dev/null)
[ -n "$CP_SERVICES" ] && [ "$CP_SERVICES" -gt 0 ] 2>/dev/null \
  && ok "control plane exposes the compose service inventory ($CP_SERVICES services)" \
  || bad "control-plane service inventory failed"

echo
echo "apps-extended: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
