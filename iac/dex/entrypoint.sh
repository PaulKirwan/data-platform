#!/bin/sh
# Render Dex client secrets from the environment. Dex itself has no env
# interpolation for static-client secrets.
set -eu

: "${DEX_UC_CLIENT_SECRET:?DEX_UC_CLIENT_SECRET is required}"
: "${DEX_SERVICES_CLIENT_SECRET:?DEX_SERVICES_CLIENT_SECRET is required}"
: "${DEX_PLATFORM_CLIENT_SECRET:?DEX_PLATFORM_CLIENT_SECRET is required}"
: "${DEX_SERVING_CLIENT_SECRET:?DEX_SERVING_CLIENT_SECRET is required}"
: "${DEX_AGENTS_CLIENT_SECRET:?DEX_AGENTS_CLIENT_SECRET is required}"

mkdir -p /data
sed \
  -e "s|\${DEX_UC_CLIENT_SECRET}|${DEX_UC_CLIENT_SECRET}|g" \
  -e "s|\${DEX_SERVICES_CLIENT_SECRET}|${DEX_SERVICES_CLIENT_SECRET}|g" \
  -e "s|\${DEX_PLATFORM_CLIENT_SECRET}|${DEX_PLATFORM_CLIENT_SECRET}|g" \
  -e "s|\${DEX_SERVING_CLIENT_SECRET}|${DEX_SERVING_CLIENT_SECRET}|g" \
  -e "s|\${DEX_AGENTS_CLIENT_SECRET}|${DEX_AGENTS_CLIENT_SECRET}|g" \
  /opt/dex-template/config.yaml > /data/config.yaml

exec /usr/local/bin/dex serve /data/config.yaml
