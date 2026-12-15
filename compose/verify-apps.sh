#!/usr/bin/env bash
# Extended application verification — UIs, streaming extras, event apps,
# telemetry pipeline, replay, DLQ, compute access paths and agents.
# Requires: foundation up, workloads verified, images built, fetched jars.
set -uo pipefail
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
set -a; source ./.env; set +a

PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }
step(){ echo "== $1"; }

JARS="$ROOT/iac/spike/jars"
SPARK="apache/spark:4.1.4-python3"
SPARK_JARS="/opt/jars/iceberg-spark-runtime-4.1_2.13-1.11.0.jar,/opt/jars/iceberg-aws-bundle-1.11.0.jar,/opt/jars/spark-sql-kafka-0-10_2.13-4.1.4.jar,/opt/jars/spark-token-provider-kafka-0-10_2.13-4.1.4.jar,/opt/jars/commons-pool2-2.12.1.jar,/opt/jars/kafka-clients-3.9.0.jar"
APPS="data-platform/apps:latest"
TOKEN_MOUNT="-v $ROOT/data/uc-tokens:/tokens:ro"
TOKEN_ENV="-e UC_TOKEN_FILE=/tokens/platform.token -e PYTHONPATH=/app"
UC_TOKEN=$(cat "$ROOT/data/uc-tokens/platform.token")
COMPOSE="docker compose -p data-platform -f docker-compose.yml --profile apps --profile compute"

docker run $TOKEN_MOUNT $TOKEN_ENV --rm -v "$ROOT/data:/d" alpine:latest sh -c 'mkdir -p /d/staging /d/checkpoints /d/ontology /d/alerts /d/grafana /d/notebooks && chmod 777 /d/staging /d/checkpoints /d/ontology /d/alerts /d/grafana /d/notebooks' >/dev/null 2>&1
# ensure the newer topics exist (kafka-init only ran at first boot)
docker exec data-platform-kafka-1 sh -c 'for t in trips.processed telemetry.replay.logs; do /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic "$t" --partitions 1 --replication-factor 1 >/dev/null 2>&1; done' 2>/dev/null || true
docker build -q -f "$ROOT/apps/Dockerfile.apps" -t "$APPS" "$ROOT/apps" >/dev/null 2>&1
docker build -q -f "$ROOT/apps/ingest/Dockerfile" -t data-platform/ingest:latest "$ROOT/apps" >/dev/null 2>&1
$COMPOSE up -d registry >/dev/null 2>&1
for _ in $(seq 1 60); do
  curl -fsS http://127.0.0.1:18081/health/ready >/dev/null 2>&1 && break
  sleep 2
done

step "lambda speed layer (kappa-parallel streaming view)"
docker rm -f verify-producer >/dev/null 2>&1
docker run $TOKEN_MOUNT $TOKEN_ENV -d --name verify-producer --network data-platform_default \
  -e SCHEMA_REGISTRY_URL=http://registry:8080 \
  data-platform/ingest:latest --mode stream --count 60 --rate 10 >/dev/null 2>&1
if docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/apps/pipelines:/opt/pipelines:ro" \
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
  -v "$JARS:/opt/jars:ro" -v "$ROOT/apps/pipelines:/opt/pipelines:ro" \
  -v "$ROOT/data/checkpoints:/opt/checkpoints" \
  -e UC_CATALOG=platform -e RUN_SECONDS=35 -e TRIGGER_SECONDS=5 \
  "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" --jars "$SPARK_JARS" \
  /opt/pipelines/telemetry_landing.py 2>&1 | grep -E "TELEMETRY-OK rows=[1-9]" >/dev/null; then
  ok "telemetry landed to obs tables"
else
  bad "telemetry landing failed"
fi
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/apps/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/rollup.py 2>&1 | grep -E "ROLLUP-OK" >/dev/null \
  && ok "telemetry rollups built" || bad "rollup failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/apps/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/replay.py 2>&1 | grep -E "REPLAY-OK" >/dev/null \
  && ok "telemetry replay emitted" || bad "replay failed"

step "reconciliation + maintenance"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/apps/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/reconcile.py 2>&1 | grep -E "RECONCILE-OK" >/dev/null \
  && ok "reconciliation metrics written" || bad "reconcile failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/apps/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/maintenance.py 2>&1 | grep -E "MAINT-OK tables=[1-9]" >/dev/null \
  && ok "iceberg maintenance ran" || bad "maintenance failed"

step "DLQ -> quarantine"
docker exec data-platform-kafka-1 sh -c "printf 'not-json\n' | /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server localhost:9092 --topic trips.dlq >/dev/null 2>&1"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e UC_CATALOG=platform -e S3_ENDPOINT=http://lakehouse:9000 \
  -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD -e AWS_REGION \
  "$APPS" python apps/ingest/dlq_consumer.py 2>&1 | grep -E "DLQ-OK quarantined_now=[1-9]" >/dev/null \
  && ok "dead-letter event quarantined" || bad "DLQ consumer failed"

step "event apps (trips processed + alert routing)"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e KAFKA_BOOTSTRAP=kafka:9092 "$APPS" python apps/events/consumer.py --mode trips --seconds 20 \
  2>&1 | grep -E "EVENTAPP-TRIPS-OK vendors=[1-9]" >/dev/null \
  && ok "trip consumer published vendor counts" || bad "trip consumer failed"
docker exec data-platform-kafka-1 sh -c "/opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic trips.processed --from-beginning --max-messages 1 --timeout-ms 10000 2>/dev/null" | grep -E "vendor_id" >/dev/null \
  && ok "trips.processed carries vendor counts" || bad "trips.processed empty"

step "compute access paths (Connect, Livy, Thrift)"
$COMPOSE up -d >/dev/null 2>&1
for _ in $(seq 1 60); do curl -fsS http://127.0.0.1:8998/batches >/dev/null 2>&1 && break; sleep 2; done
curl -fsS http://127.0.0.1:8998/batches >/dev/null 2>&1 && ok "Livy server up" || bad "Livy down"
for _ in $(seq 1 60); do docker exec data-platform-spark-sts-1 bash -c 'echo > /dev/tcp/127.0.0.1/10000' 2>/dev/null && break; sleep 2; done
BEELINE=$(docker exec data-platform-spark-sts-1 /opt/spark/bin/beeline -u "jdbc:hive2://127.0.0.1:10000" -n spike -e "SELECT 40+2 AS answer;" 2>/dev/null | grep -E "42")
[ -n "$BEELINE" ] && ok "Thrift Server JDBC returns 42" || bad "Thrift JDBC failed"

step "notebook analytics (Jupyter -> Spark Connect -> UC)"
docker build -q -t data-platform/jupyter:latest "$ROOT/apps/notebooks" >/dev/null 2>&1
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
  docker exec data-platform-jupyter-1 jupyter nbconvert --to notebook --execute \
    "/work/examples/$NAME.ipynb" --output "/tmp/$NAME-executed.ipynb" >/dev/null 2>&1 || NB_FAIL=1
  docker exec data-platform-jupyter-1 sh -c "grep -q '$MARKER' '/tmp/$NAME-executed.ipynb'" 2>/dev/null || NB_FAIL=1
done
[ "$NB_FAIL" -eq 0 ] && ok "3 example notebooks executed (Spark Connect + platform APIs)" \
  || bad "notebook execution failed"


step "grafana dashboards (core Prometheus over serving metrics)"
$COMPOSE up -d semantic-api serving grafana alert-bridge ontology-api >/dev/null 2>&1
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

step "ontology graph store + agents"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" \
  -v "$ROOT/data/ontology:/data" -w /app \
  -e MODELS_DIR=/app/apps/semantic/models -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/serving.token \
  -e ONTOLOGY_DB=/data/ontology.db "$APPS" python apps/ontology/build.py 2>&1 | grep -E "ONTOLOGY-OK" >/dev/null \
  && ok "ontology graph built" || bad "ontology build failed"
docker rm -f verify-gateway >/dev/null 2>&1
docker run $TOKEN_MOUNT $TOKEN_ENV -d --name verify-gateway --network data-platform_default \
  -v "$ROOT/apps:/app/apps:ro" -w /app "$APPS" python apps/agents/gateway_stub.py >/dev/null 2>&1
sleep 2
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e MODEL_GATEWAY_URL=http://verify-gateway:8080 "$APPS" python apps/agents/llm_client.py 2>&1 | grep -E "LLMCLIENT-OK|LLMCLIENT-CHAT-OK" >/dev/null \
  && ok "Model Gateway contract client works" || bad "LLM client failed"
for _ in $(seq 1 30); do curl -fsS http://127.0.0.1:8001/health >/dev/null 2>&1 && break; sleep 2; done
for _ in $(seq 1 30); do curl -fsS http://127.0.0.1:8087/health >/dev/null 2>&1 && break; sleep 2; done
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e DOCS_MCP_URL=http://docs-mcp:8087/mcp "$APPS" python apps/agents/docs_mcp.py --brief 2>&1 | grep -E "DOCS-MCP-OK" >/dev/null \
  && ok "agent tools ground in the documentation MCP" || bad "docs MCP grounding failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e SEMANTIC_URL=http://semantic-api:8000 -e ONTOLOGY_URL=http://ontology-api:8004 \
  -e SERVING_URL=http://serving:8002 -e DOCS_MCP_URL=http://docs-mcp:8087/mcp \
  "$APPS" python apps/agents/tools.py 2>&1 | grep -E "TOOLS-OK" >/dev/null \
  && ok "agent data tools resolve catalog/metrics/ontology/serving" || bad "agent tools failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e AGENT_UC_TOKEN_FILE=/tokens/agents.token -e DOCS_MCP_URL=http://docs-mcp:8087/mcp \
  -e SPARK_CONNECT_URL=sc://spark-connect:15002 \
  "$APPS" python apps/agents/tools.py --sql "SELECT COUNT(*) AS n FROM unity.kappa.trips" 2>&1 | grep -E "TOOLS-SPARK-SQL-OK" >/dev/null \
  && ok "agent read-only Spark SQL query succeeds with svc-agents" || bad "agent Spark SQL query failed"
REJECT_OUTPUT=$(docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e AGENT_UC_TOKEN_FILE=/tokens/agents.token -e DOCS_MCP_URL=http://docs-mcp:8087/mcp \
  -e SPARK_CONNECT_URL=sc://spark-connect:15002 \
  "$APPS" python apps/agents/tools.py --sql "DROP TABLE unity.kappa.trips" 2>&1 || true)
if grep -q "TOOLS-SPARK-SQL-FAILED" <<<"$REJECT_OUTPUT"; then
  ok "agent Spark SQL rejects mutating statements"
else
  bad "agent Spark SQL accepted a mutating statement"
fi
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e SEMANTIC_URL=http://semantic-api:8000 -e KAFKA_BOOTSTRAP=kafka:9092 \
  "$APPS" python apps/agents/monitor.py --out /tmp/monitor-report.json 2>&1 | grep -E "AGENT-OK" >/dev/null \
  && ok "monitor published findings" || bad "monitor failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e AGENT_UC_TOKEN_FILE=/tokens/agents.token -e KAFKA_BOOTSTRAP=kafka:9092 \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e S3_ENDPOINT=http://lakehouse:9000 -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD \
  -e AWS_REGION "$APPS" python apps/agents/evaluate.py --incident INC-HEALTHY-01 \
  --out /tmp/agent-evaluation.json 2>&1 | grep -E "EVAL-OK" >/dev/null \
  && ok "evaluation consumes alerts findings and reads UC telemetry" || bad "agent evaluation failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" \
  -v "$ROOT/data/ontology:/data" -w /app \
  -e MODELS_DIR=/app/apps/semantic/models -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/serving.token \
  -e ONTOLOGY_DB=/data/ontology.db "$APPS" python apps/ontology/build.py 2>&1 | grep -E "ONTOLOGY-OK" >/dev/null \
  && ok "ontology graph built" || bad "ontology build failed"
docker rm -f verify-gateway >/dev/null 2>&1

step "gold exports + Kyuubi JDBC (governed path)"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/apps:/app/apps:ro" -w /app \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e UC_CATALOG=platform -e S3_ENDPOINT=http://lakehouse:9000 \
  -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD -e AWS_REGION \
  "$APPS" python apps/pipelines/exports.py 2>&1 | grep -E "EXPORTS-OK rows=[1-9]" >/dev/null \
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
[ "$EXPORTED" = "3" ] && ok "Kyuubi JDBC reads the BI export (3 vendors)" \
  || bad "Kyuubi export read failed ($EXPORTED)"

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
  -v "$JARS:/opt/jars:ro" -v "$ROOT/apps/pipelines:/opt/pipelines:ro" \
  -e UC_CATALOG=platform "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" \
  --jars "$SPARK_JARS" /opt/pipelines/reconcile.py 2>&1 | grep -E "RECONCILE-OK .*flink=[0-9]" >/dev/null \
  && ok "three-way reconciliation includes flink" || bad "three-way reconcile failed"

step "platform portal (landing + config registry)"
$COMPOSE up -d portal >/dev/null 2>&1
PORTAL_UP=0
for _ in $(seq 1 30); do
  curl -fsS http://127.0.0.1:8005/api/overview >/dev/null 2>&1 && { PORTAL_UP=1; break; }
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
[ "$CUBE_LINK" = "http://127.0.0.1:14000" ] \
  && ok "portal links to Cube" || bad "portal Cube link ($CUBE_LINK)"
[ "$TRINO_LINK" = "http://127.0.0.1:8085" ] \
  && ok "portal links to Trino" || bad "portal Trino link ($TRINO_LINK)"
[ "$DAGSTER_LINK" = "http://127.0.0.1:13002" ] \
  && ok "portal links to Dagster" || bad "portal Dagster link ($DAGSTER_LINK)"
[ "$METABASE_LINK" = "http://127.0.0.1:13001" ] \
  && ok "portal links to Metabase" || bad "portal Metabase link ($METABASE_LINK)"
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

echo
echo "apps-extended: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
