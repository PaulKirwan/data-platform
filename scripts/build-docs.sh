#!/usr/bin/env bash
# Build the Zensical documentation site locally using the pinned image.
#
# The site uses static SVG exports of the draw.io architecture diagrams in
# place of the Mermaid blocks in the D4-generated Markdown. Run
# scripts/export-architecture-svg.sh first when the sidecar changed.
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"

python3 scripts/prepare-docs-site.py --source "$ROOT" --out "$ROOT/build/docs-site"
docker run --rm \
  --user "$(id -u):$(id -g)" \
  -v "$ROOT":/repo \
  -w /repo/build/docs-site \
  zensical/zensical:0.1.6 \
  build --clean

echo "DOCS-BUILD-OK site=$ROOT/build/docs-site/site"
