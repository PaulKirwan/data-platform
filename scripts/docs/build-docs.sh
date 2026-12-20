#!/usr/bin/env bash
# Build the Zensical documentation site locally using the pinned image.
#
# The site shows tabs of all compiled formats per architecture page: Draw.io
# SVG (default), PlantUML render, Structurizr render, Mermaid, PlantUML source
# and Structurizr DSL. Run scripts/d4/export-architecture-svg.sh first when the
# sidecar changed; the PlantUML and Structurizr renders are produced below from
# the committed D4 sources using the pinned Docker images.
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$ROOT"

# Render the PlantUML and Structurizr SVG tabs from the committed D4 sources.
# (The draw.io SVG exports come from scripts/d4/export-architecture-svg.sh.)
bash "$ROOT/scripts/d4/render-puml-svgs.sh"
bash "$ROOT/scripts/d4/render-structurizr-svgs.sh"
CP_ARCH="$ROOT/docs/domains/delivery/control-plane/architecture"
if [ -d "$CP_ARCH" ]; then
  bash "$ROOT/scripts/d4/render-puml-svgs.sh" "$CP_ARCH"
  bash "$ROOT/scripts/d4/render-structurizr-svgs.sh" "$CP_ARCH"
fi

python3 scripts/docs/prepare-docs-site.py --source "$ROOT" --out "$ROOT/build/docs-site"
docker run --rm \
  --user "$(id -u):$(id -g)" \
  -v "$ROOT":/repo \
  -w /repo/build/docs-site \
  zensical/zensical:0.1.6 \
  build --clean

echo "DOCS-BUILD-OK site=$ROOT/build/docs-site/site"
