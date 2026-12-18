#!/usr/bin/env bash
# Build the Zensical documentation site locally using the pinned image.
#
# The site shows tabs of all compiled formats per architecture page: Draw.io
# SVG (default), PlantUML render, Structurizr render, Mermaid, PlantUML source
# and Structurizr DSL. Run scripts/export-architecture-svg.sh first when the
# sidecar changed; the PlantUML and Structurizr renders are produced below from
# the committed D4 sources using the pinned Docker images.
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"

# Render the PlantUML and Structurizr SVG tabs from the committed D4 sources.
# (The draw.io SVG exports come from scripts/export-architecture-svg.sh.)
bash "$ROOT/scripts/render-puml-svgs.sh"
bash "$ROOT/scripts/render-structurizr-svgs.sh"

python3 scripts/prepare-docs-site.py --source "$ROOT" --out "$ROOT/build/docs-site"
docker run --rm \
  --user "$(id -u):$(id -g)" \
  -v "$ROOT":/repo \
  -w /repo/build/docs-site \
  zensical/zensical:0.1.6 \
  build --clean

echo "DOCS-BUILD-OK site=$ROOT/build/docs-site/site"
