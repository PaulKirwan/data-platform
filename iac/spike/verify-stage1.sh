#!/usr/bin/env bash
# Spike stage 1 verification — DEC-DP-013.
# Exercises: REST API live, metastore round-trip through PostgreSQL,
# object storage reachable. Exits non-zero on any failure.
set -uo pipefail

cd "$(dirname "$0")"
set -a; source ./.env; set +a
BASE="${UC_BASE:-http://127.0.0.1:8080/api/2.1/unity-catalog}"
NS="spike_ns_$(date +%s)"
TABLE="${NS}.spike_table"
PASS=0; FAIL=0

ok()   { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad()  { echo "  ✗ $1"; FAIL=$((FAIL+1)); }
step() { echo "== $1"; }

step "UC REST API live"
if curl -fsS "${BASE}/catalogs" >/dev/null 2>&1; then ok "GET /catalogs"; else bad "GET /catalogs"; fi

step "Create catalog / schema / table via REST (metastore round-trip)"
CAT=$(curl -fsS -X POST "${BASE}/catalogs" -H 'Content-Type: application/json' \
  -d "{\"name\": \"$NS\", \"comment\": \"spike\", \"storage_root\": \"s3://${LAKEHOUSE_BUCKET}/spike/$NS\"}" 2>&1)
echo "$CAT" | grep -q '"name"' && ok "create catalog $NS" || bad "create catalog: $CAT"

SCH=$(curl -fsS -X POST "${BASE}/schemas" -H 'Content-Type: application/json' \
  -d "{\"name\": \"spike_schema\", \"catalog_name\": \"$NS\"}" 2>&1)
echo "$SCH" | grep -q '"name"' && ok "create schema $NS.spike_schema" || bad "create schema: $SCH"

TBL=$(curl -fsS -X POST "${BASE}/tables" -H 'Content-Type: application/json' -d @- 2>&1 <<EOF
{
  "name": "spike_table",
  "catalog_name": "$NS",
  "schema_name": "spike_schema",
  "table_type": "EXTERNAL",
  "data_source_format": "PARQUET",
  "storage_location": "s3://${LAKEHOUSE_BUCKET}/spike/$NS/external/spike_table",
  "columns": [
    {"name": "vendor_id", "type_text": "int", "type_name": "INT", "position": 0,
     "type_json": "{\"name\":\"vendor_id\",\"type\":\"integer\",\"nullable\":false,\"metadata\":{}}", "nullable": false},
    {"name": "pickup_ts", "type_text": "timestamp", "type_name": "TIMESTAMP", "position": 1,
     "type_json": "{\"name\":\"pickup_ts\",\"type\":\"timestamp\",\"nullable\":false,\"metadata\":{}}", "nullable": false}
  ]
}
EOF
)
echo "$TBL" | grep -q '"name"' && ok "create external table $TABLE" || bad "create table: $TBL"

step "Metadata survives a UC restart (PostgreSQL persistence)"
docker compose -f docker-compose.yml --project-directory . restart unitycatalog >/dev/null 2>&1
for _ in $(seq 1 30); do
  curl -fsS "${BASE}/catalogs" >/dev/null 2>&1 && break
  sleep 2
done
if curl -fsS "${BASE}/catalogs" 2>/dev/null | grep -q "$NS"; then
  ok "catalog $NS present after restart"
else
  bad "catalog $NS missing after restart"
fi
if curl -fsS "${BASE}/tables/${NS}.spike_schema.spike_table" 2>/dev/null | grep -q '"name"'; then
  ok "table ${NS}.spike_schema.spike_table present after restart"
else
  bad "table missing after restart"
fi

step "Object storage reachable (S3 API)"
if docker run --rm --network spike_default --env-file .env docker.io/pgsty/silo:RELEASE.2026-10-26T00-00-00Z \
  sh -c 'mc alias set chk http://lakehouse:9000 "$LAKEHOUSE_ROOT_USER" "$LAKEHOUSE_ROOT_PASSWORD" >/dev/null 2>&1 &&
         echo spike-marker | mc pipe "chk/lakehouse/.spike/stage1-marker" >/dev/null 2>&1 &&
         mc stat "chk/lakehouse/.spike/stage1-marker" >/dev/null 2>&1 && echo BUCKET-OK' \
  2>&1 | grep -q BUCKET-OK; then
  ok "S3 write+read round-trip on bucket lakehouse"
else
  bad "S3 round-trip check failed"
fi

echo
echo "stage 1: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
