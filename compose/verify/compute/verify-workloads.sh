#!/usr/bin/env bash
# Workload verification — the application layer end to end.
# Requires the foundation stacked up (compose/verify/storage/verify-foundation.sh first) and
# the fetched Spark jars (iac/spike/README.md).
#
# Covers: TLC seed loader (batch + stream), Bronze batch load, Kappa streaming,
# serving API reads, semantic API + validator, ontology build, agents monitor,
# OTel collector -> Kafka, and the chaos drill.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"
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
TOKEN_ENV="-e UC_TOKEN_FILE=/tokens/platform.token -e PYTHONPATH=/app/src"

mkdir -p ../data/staging ../data/staging/tlc ../data/checkpoints
chmod 777 ../data/staging ../data/staging/tlc ../data/checkpoints 2>/dev/null || true

# Ensure the platform catalog + schemas exist (admin token).
UC_ADMIN_TOKEN=$(docker exec data-platform-unitycatalog-1 cat etc/conf/token.txt)
curl -fsS -X POST http://127.0.0.1:18080/api/2.1/unity-catalog/catalogs \
  -H "Authorization: Bearer $UC_ADMIN_TOKEN" -H 'Content-Type: application/json' \
  -d "{\"name\":\"platform\",\"storage_root\":\"s3://${LAKEHOUSE_BUCKET}/platform\"}" >/dev/null 2>&1 || true
curl -fsS -X POST http://127.0.0.1:18080/api/2.1/unity-catalog/catalogs/platform/schemas \
  -H "Authorization: Bearer $UC_ADMIN_TOKEN" -H 'Content-Type: application/json' -d '{"name":"bronze"}' >/dev/null 2>&1 || true
curl -fsS -X POST http://127.0.0.1:18080/api/2.1/unity-catalog/catalogs/platform/schemas \
  -H "Authorization: Bearer $UC_ADMIN_TOKEN" -H 'Content-Type: application/json' -d '{"name":"kappa"}' >/dev/null 2>&1 || true

step "real TLC download + batch parquet"
docker build -q -f "$ROOT/src/alembic_platform/streaming/ingest/Dockerfile" -t data-platform/ingest:latest "$ROOT/src" >/dev/null 2>&1
rm -f "$ROOT/data/staging/tlc/green_tripdata_2024-05.parquet"
DOWNLOAD_OUT=$(docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/data/staging:/data" \
  data-platform/ingest:latest --mode download --dataset green --month 2024-05 2>&1)
if printf '%s' "$DOWNLOAD_OUT" | grep -E "TLC-DOWNLOAD-OK dataset=green month=2024-05 .*sha256=[0-9a-f]{64} cached=false" >/dev/null; then
  ok "pinned real TLC dataset downloaded and checksum verified"
else
  bad "real TLC download failed"
  printf '%s\n' "$DOWNLOAD_OUT" | tail -3
fi
BATCH_OUT=$(docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/data/staging:/data" \
  data-platform/ingest:latest --mode batch --dataset green --month 2024-05 2>&1)
if printf '%s' "$BATCH_OUT" | grep -E "BATCH-OK rows=60994 .*source=tlc" >/dev/null; then
  ok "real TLC batch parquet written (61,003 source -> 60,994 contract rows)"
else
  bad "real TLC batch parquet failed"
  printf '%s\n' "$BATCH_OUT" | tail -3
fi

step "bronze batch load (Spark 4.1 -> UC -> Silo)"
if docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -v "$ROOT/data/staging:/opt/data:ro" -e UC_CATALOG=platform \
  "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" --jars "$SPARK_JARS" \
  /opt/pipelines/bronze_load.py 2>&1 | grep -E "BRONZE-OK rows=60994" >/dev/null; then
  ok "bronze.trips loaded from real TLC batch"
else
  bad "bronze load failed"
fi

step "bronze replay -> Kafka window (DEC-DP-010)"
REPLAY_TOPIC=trips.replay.verify
docker exec data-platform-kafka-1 /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 \
  --delete --if-exists --topic "$REPLAY_TOPIC" >/dev/null 2>&1 || true
docker exec data-platform-kafka-1 /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 \
  --create --if-not-exists --topic "$REPLAY_TOPIC" --partitions 1 --replication-factor 1 >/dev/null 2>&1
sleep 1
REPLAY_OUT=$(docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$ROOT/data/staging:/data" -v "$ROOT/data/uc-tokens:/tokens:ro" \
  -e UC_TOKEN_FILE=/tokens/serving.token \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e UC_CATALOG=platform -e S3_ENDPOINT=http://lakehouse:9000 \
  -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD -e AWS_REGION \
  data-platform/ingest:latest --mode replay \
  --from-time 2024-05-01T00:00:00 --to-time 2024-05-01T01:00:00 \
  --count 20 --rate 50 --topic "$REPLAY_TOPIC" 2>&1)
if printf '%s' "$REPLAY_OUT" | grep -E "REPLAY-OK produced=20/20 rejected=0 .*source=bronze" >/dev/null; then
  ok "Bronze replay re-streamed 20 rows from the selected pickup window"
else
  bad "Bronze replay failed"
  printf '%s\n' "$REPLAY_OUT" | tail -3
fi
REPLAY_MSG=$(docker exec data-platform-kafka-1 sh -c \
  "/opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 \
   --topic $REPLAY_TOPIC --from-beginning --max-messages 1 --timeout-ms 10000 2>/dev/null" 2>/dev/null)
if printf '%s' "$REPLAY_MSG" | python3 -c '
import datetime, json, sys
event = json.load(sys.stdin)
pickup = datetime.datetime.fromisoformat(event["pickup_datetime"])
assert datetime.datetime(2024, 5, 1, 0, 0) <= pickup < datetime.datetime(2024, 5, 1, 1, 0)
expected = "-".join([str(event["vendor_id"]), event["pickup_datetime"], str(event["pickup_location_id"])])
assert event["trip_key"] == expected
' 2>/dev/null; then
  ok "replayed event is inside the window with a deterministic trip_key"
else
  bad "replayed event window/trip_key check failed"
fi

step "kappa streaming (Kafka -> Iceberg, vended creds)"
docker rm -f verify-producer >/dev/null 2>&1
docker run $TOKEN_MOUNT $TOKEN_ENV -d --name verify-producer --network data-platform_default \
  -v "$ROOT/data/staging:/data" \
  data-platform/ingest:latest --mode stream --source tlc --count 150 --rate 10 >/dev/null 2>&1
sleep 2
if docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default \
  -v "$JARS:/opt/jars:ro" -v "$ROOT/src/alembic_platform/compute/pipelines:/opt/pipelines:ro" \
  -v "$ROOT/data/checkpoints:/opt/checkpoints" \
  -e UC_CATALOG=platform -e RUN_SECONDS=70 -e TRIGGER_SECONDS=10 \
  "$SPARK" /opt/spark/bin/spark-submit --master "local[*]" --jars "$SPARK_JARS" \
  /opt/pipelines/kappa_stream.py 2>&1 | grep -E "KAPPA-OK rows=[1-9]" >/dev/null; then
  ok "kappa.trips streamed rows"
else
  bad "kappa stream failed"
fi
docker rm -f verify-producer >/dev/null 2>&1

step "serving API (PyIceberg -> UC REST)"
docker rm -f verify-serving >/dev/null 2>&1
docker run $TOKEN_MOUNT $TOKEN_ENV -d --name verify-serving --network data-platform_default -p 127.0.0.1:8002:8002 \
  -v "$ROOT/src:/app/src:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/serving.token \
  -e ICEBERG_URI=http://unitycatalog:8080/api/2.1/unity-catalog/iceberg \
  -e UC_CATALOG=platform -e TRIPS_TABLE=kappa.trips \
  -e S3_ENDPOINT=http://lakehouse:9000 \
  -e LAKEHOUSE_ROOT_USER -e LAKEHOUSE_ROOT_PASSWORD -e AWS_REGION \
  "$APPS" uvicorn alembic_platform.serving.api:app --host 0.0.0.0 --port 8002 >/dev/null 2>&1
sleep 5
if curl -fsS http://127.0.0.1:8002/trips/summary 2>/dev/null | grep -qE '"rows": ?[1-9]'; then
  ok "serving summary returns rows + metrics"
else
  bad "serving summary failed"
fi

step "semantic API + validator (Ossie)"
docker rm -f verify-semantic >/dev/null 2>&1
docker run $TOKEN_MOUNT $TOKEN_ENV -d --name verify-semantic --network data-platform_default -p 127.0.0.1:8001:8000 \
  -v "$ROOT/src:/app/src:ro" -w /app -e MODELS_DIR=/app/src/alembic_platform/semantics/models \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/serving.token \
  "$APPS" uvicorn alembic_platform.semantics.api:app --host 0.0.0.0 --port 8000 >/dev/null 2>&1
sleep 4
curl -fsS http://127.0.0.1:8001/metrics/revenue 2>/dev/null | grep -E "executable_sql" >/dev/null \
  && ok "metric endpoint serves executable SQL" || bad "metric endpoint failed"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e MODELS_DIR=/app/src/alembic_platform/semantics/models -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/serving.token \
  "$APPS" python src/alembic_platform/semantics/validate.py 2>&1 | grep -E "VALIDATOR-OK" >/dev/null \
  && ok "validator passes (bound tables exist)" || bad "validator failed"

step "ontology builder"
ONTOLOGY_OUT=$(docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e MODELS_DIR=/app/src/alembic_platform/semantics/models -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/serving.token \
  -e ONTOLOGY_DB=/tmp/ontology.db "$APPS" python src/alembic_platform/semantics/ontology/build.py 2>&1)
if printf '%s' "$ONTOLOGY_OUT" | grep -E "ONTOLOGY-OK" >/dev/null; then
  ok "ontology graph built"
else
  bad "ontology build failed"
fi
if printf '%s' "$ONTOLOGY_OUT" | grep -E "curated_relations=[1-9]" >/dev/null; then
  ok "Git-curated ontology relations merged"
else
  bad "curated ontology relations missing"
fi

step "agents monitor (findings + alerts + evaluation)"
docker run $TOKEN_MOUNT $TOKEN_ENV --rm --network data-platform_default -v "$ROOT/src:/app/src:ro" -w /app \
  -e UC_BASE=http://unitycatalog:8080/api/2.1/unity-catalog -e UC_TOKEN_FILE=/tokens/agents.token \
  -e SEMANTIC_URL=http://verify-semantic:8000 -e KAFKA_BOOTSTRAP=kafka:9092 \
  "$APPS" python src/alembic_platform/agents/monitor.py 2>&1 | grep -E "AGENT-OK" >/dev/null \
  && ok "monitor ran and published alerts" || bad "monitor failed"

step "OTel collector -> Kafka"
docker rm -f verify-otel >/dev/null 2>&1
docker run $TOKEN_MOUNT $TOKEN_ENV -d --name verify-otel --network data-platform_default -p 127.0.0.1:14318:4318 \
  -v "$ROOT/iac/observability/otel/collector-config.yaml:/etc/iac/observability/otel/config.yaml:ro" \
  otel/opentelemetry-collector-contrib:0.120.0 --config=/etc/iac/observability/otel/config.yaml >/dev/null 2>&1
sleep 6
curl -fsS -X POST http://127.0.0.1:14318/v1/logs -H 'Content-Type: application/json' \
  -d '{"resourceLogs":[{"resource":{"attributes":[{"key":"service.name","value":{"stringValue":"verify"}}]},"scopeLogs":[{"logRecords":[{"timeUnixNano":"'$(date +%s)000000000'","severityText":"INFO","body":{"stringValue":"otel-verify-marker"}}]}]}]}' >/dev/null 2>&1
sleep 4
docker exec data-platform-kafka-1 sh -c "/opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic telemetry.live.logs --from-beginning --timeout-ms 8000 2>/dev/null" | grep -E "otel-verify-marker" >/dev/null \
  && ok "collector exported to telemetry.live.logs" || bad "collector export failed"

step "chaos drill"
bash "$ROOT/scripts/operations/drill.sh" 2>&1 | grep -E "chaos: [0-9]+ passed, 0 failed" >/dev/null \
  && ok "chaos drill" || bad "chaos drill failed"

docker rm -f verify-serving verify-semantic verify-otel >/dev/null 2>&1
echo
echo "workloads: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
