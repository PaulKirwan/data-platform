#!/usr/bin/env bash
# Export every D4-generated .drawio architecture diagram to a static SVG.
#
# The D4 sidecar remains the source of truth; these SVGs are derived assets used
# by the documentation site in place of the Mermaid code blocks. Re-run this
# after `compile-all.py` whenever the sidecar changes.
#
# Requires draw.io desktop's CLI. Set DRAWIO to the executable if it is not on
# PATH (for example ~/.local/bin/drawio).
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
DRAWIO=${DRAWIO:-$(command -v drawio || true)}

if [ -z "$DRAWIO" ] || [ ! -x "$DRAWIO" ]; then
  echo "error: draw.io CLI not found; set DRAWIO=/path/to/drawio" >&2
  exit 2
fi

count=0
for source in "$ROOT"/docs/architecture/*.drawio; do
  [ -e "$source" ] || continue
  output="${source%.drawio}.svg"
  echo "SVG  $(basename "$source") -> $(basename "$output")"
  "$DRAWIO" --no-sandbox \
    --export --format svg --theme light --border 10 --size diagram --optimize-svg \
    --output "$output" "$source" >/dev/null 2>&1
  count=$((count + 1))
done

echo "SVG-EXPORT-OK files=$count"
