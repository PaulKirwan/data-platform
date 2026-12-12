#!/bin/bash
# @arch-rel: REL-TRINO-UC-01
# @arch-rel: REL-TRINO-LAKEHOUSE-01
set -euo pipefail

: "${LAKEHOUSE_ROOT_USER:?LAKEHOUSE_ROOT_USER is required}"
: "${LAKEHOUSE_ROOT_PASSWORD:?LAKEHOUSE_ROOT_PASSWORD is required}"
: "${AWS_REGION:=us-east-1}"

# The image's /etc/trino is mounted read-only. Render a writable etc directory
# under the container data volume so generated credentials never touch the
# repository.
etc_dir=/data/generated/etc
mkdir -p "$etc_dir/catalog"
cp /etc/trino/config.properties /etc/trino/jvm.config /etc/trino/node.properties "$etc_dir/"

template=/opt/trino-template/iceberg.properties
out="$etc_dir/catalog/iceberg.properties"
: > "$out"
while IFS= read -r line || [ -n "$line" ]; do
  line=${line//'${LAKEHOUSE_ROOT_USER}'/$LAKEHOUSE_ROOT_USER}
  line=${line//'${LAKEHOUSE_ROOT_PASSWORD}'/$LAKEHOUSE_ROOT_PASSWORD}
  line=${line//'${AWS_REGION}'/$AWS_REGION}
  printf '%s\n' "$line" >> "$out"
done < "$template"

exec /usr/lib/trino/bin/launcher run --etc-dir "$etc_dir"
