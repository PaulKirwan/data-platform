# Documentation site verification

- date: 2026-12-12
- build: `bash scripts/build-docs.sh` → **No issues found**
- runtime verification: `bash compose/verify-docs.sh` → **12 passed, 0 failed**
- images: `zensical/zensical:0.1.6`, `nginx:1.29.8-alpine`
- diagram exporter: draw.io desktop **32.8.0**

## Checks

| Check | Result |
| :--- | :--- |
| Zensical strict build (pages and anchors) | PASS — no issues |
| Home page | PASS |
| User guide landing page | PASS |
| Kyuubi connection recipe | PASS |
| Compiled `L3-docs` architecture view | PASS |
| Architecture page embeds the draw.io SVG | PASS |
| SVG export is served | PASS |
| D4 sidecar published at `/system.arch.yaml` | PASS |
| Raw `L3-docs.mmd` served as text | PASS |
| nginx health check | PASS (healthy) |
| MCP health and index | PASS |
| MCP Streamable HTTP smoke test | PASS |

The built site contains 50 Markdown documents, the compiled architecture views
for L1, L2 and all twelve L3 focuses, the decision log, planning tickets, evidence
and the user guide. Generated pages link to the sidecar at the site root; the
sidecar is copied into the image at build time and is not committed twice.

## SVG architecture rendering

`scripts/export-architecture-svg.sh` exports every `docs/architecture/*.drawio`
file to a matching `.svg` using the draw.io desktop CLI. The site staging step
(`scripts/prepare-docs-site.py`) replaces the Mermaid blocks in the generated
architecture Markdown with responsive `<img>` elements pointing at those SVGs.
The committed D4 Markdown still contains Mermaid, so the compiler artifacts
remain deterministic.

Regenerate after a sidecar change:

```bash
python3 scripts/compile-all.py --arch system.arch.yaml
bash scripts/export-architecture-svg.sh
bash scripts/build-docs.sh
```

## Notes

- The site is read-only at runtime (`read_only: true`) with tmpfs for nginx
  cache, PID and logs.
- The raw `.mmd`, `.drawio`, `.puml`, `.dsl` and `.yaml` artifacts are served
  as text rather than downloads.
- The same image build produces the MCP index; see
  [docs-mcp.md](docs-mcp.md).
