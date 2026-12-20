#!/usr/bin/env bash
# Download one governed Parquet export for local inspection (DBCode, DuckDB).
#
# Silo stores S3 objects in its own on-disk layout, so the files under
# data/lakehouse are not directly readable Parquet. This helper streams a real
# object through the S3 API to data/dbcode/, where a local Parquet client can
# open it. The downloaded file is a point-in-time copy, not a table snapshot.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"

if [ -f ./.env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

: "${LAKEHOUSE_ROOT_USER:?LAKEHOUSE_ROOT_USER is required}"
: "${LAKEHOUSE_ROOT_PASSWORD:?LAKEHOUSE_ROOT_PASSWORD is required}"
: "${LAKEHOUSE_BUCKET:=lakehouse}"
: "${LAKEHOUSE_HOST:=lakehouse}"

PREFIX=${1:-platform/exports/trips_by_vendor/data/}
PREFIX=${PREFIX%/}/
OUT_DIR="$ROOT/data/lakehouse/dbcode"
COMPOSE="docker compose -p data-platform -f docker-compose.yml"

if ! mkdir -p "$OUT_DIR" 2>/dev/null; then
  # data/ is often created root-owned by the containers; create the download
  # directory through the lakehouse container and hand it to the host user.
  $COMPOSE exec -T lakehouse sh -c \
    "mkdir -p /data/dbcode && chown $(id -u):$(id -g) /data/dbcode"
fi

$COMPOSE exec -T lakehouse mc alias set local "http://${LAKEHOUSE_HOST}:9000" \
  "$LAKEHOUSE_ROOT_USER" "$LAKEHOUSE_ROOT_PASSWORD" >/dev/null

OBJECT=$($COMPOSE exec -T lakehouse mc ls --recursive "local/${LAKEHOUSE_BUCKET}/${PREFIX}" \
  | awk '{print $NF}' | grep '\.parquet$' | tail -1)
if [ -z "${OBJECT:-}" ]; then
  echo "No Parquet object under s3://${LAKEHOUSE_BUCKET}/${PREFIX}" >&2
  exit 1
fi

NAME=$(basename "$OBJECT")
$COMPOSE exec -T lakehouse mc cat "local/${LAKEHOUSE_BUCKET}/${PREFIX}${OBJECT}" \
  > "$OUT_DIR/$NAME"

if ! head -c 4 "$OUT_DIR/$NAME" | grep -q 'PAR1'; then
  echo "Downloaded object is not Parquet: $OUT_DIR/$NAME" >&2
  exit 1
fi

echo "PARQUET-OK file=$OUT_DIR/$NAME bytes=$(stat -c '%s' "$OUT_DIR/$NAME")"
