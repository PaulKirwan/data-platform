# Documentation site verification

- date: 2026-12-18
- build: `bash scripts/docs/build-docs.sh` → **No issues found**
- runtime verification: `bash compose/verify/docs/verify-docs.sh` → **31 passed, 0 failed**
- images: `zensical/zensical:0.1.6`, `nginx:1.29.8-alpine`
- diagram renderers: draw.io desktop **32.8.0**, PlantUML **1.2024.8**,
  Structurizr CLI **2026.09.19** (pinned Docker images for the latter two)

## Checks

| Check | Result |
| :--- | :--- |
| Zensical strict build (pages and anchors) | PASS — no issues |
| Home page | PASS |
| Local reference credentials page (`/reference/local-credentials/`) | PASS |
| User guide landing page | PASS |
| Kyuubi connection recipe | PASS |
| Compiled `L3-docs` architecture view | PASS |
| Architecture page embeds the draw.io SVG and six format tabs | PASS |
| Architecture page embeds the PlantUML and Structurizr renders | PASS |
| Architecture page includes the live Mermaid tab | PASS |
| PlantUML/Structurizr SVG renders and notation key serve | PASS |
| L2 filtered view tabs and PlantUML/Structurizr sources serve | PASS |
| D4 sidecar published at `/system.arch.yaml` | PASS |
| Raw `L3-docs.mmd` served as text | PASS |
| nginx health check | PASS (healthy) |
| MCP health and index | PASS |
| MCP Streamable HTTP smoke test | PASS |

The built site contains the user guide, the compiled architecture views for L1,
the four filtered L2 views and all L3 focuses, the decision log, planning
tickets, evidence and the sidecar. Generated pages link to the sidecar at the
site root; the sidecar is copied into the image at build time and is not
committed twice.

## Architecture diagram rendering

The documentation site renders every architecture page with horizontal tabs for
all compiled representations:

- **Rendered (SVG)** — draw.io SVG export (`<stem>.svg`, authoritative default);
- **PlantUML render** — `<stem>.puml.svg` rendered from the C4-PlantUML source;
- **Structurizr render** — `structurizr-<stem>.svg` exported by Structurizr
  and rendered with PlantUML, with a link to the per-view notation key
  `structurizr-<stem>-key.svg`;
- **Local reference credentials** — `reference/local-credentials.md` lists
  loopback local usernames/passwords and service-credential placeholders for
  every system, explicitly warning that git-ignored `.env` files are the
  source of truth and never committing runtime secrets.
- **Mermaid** — the committed `.mmd` source including its provenance header,
  rendered live by Zensical's Mermaid integration;
- **PlantUML source** — the committed `.puml` source (closed with `@enduml`);
- **Structurizr DSL** — the committed `.dsl` source.

`scripts/docs/prepare-docs-site.py` reads the committed artifacts under
`docs/architecture/` and replaces each generated page's Mermaid block in a
staging copy with those tabs, so the D4 Markdown artifacts stay deterministic.
`scripts/docs/build-docs.sh` runs the PlantUML and Structurizr render scripts before
preparing the staging tree.

Regenerate after a sidecar/view change:

```bash
python3 scripts/d4/compile-all.py --arch system.arch.yaml --config d4.config.yaml --views d4.views.yaml
bash scripts/d4/export-architecture-svg.sh
bash scripts/d4/render-puml-svgs.sh
bash scripts/d4/render-structurizr-svgs.sh
bash scripts/docs/build-docs.sh
```

`export-architecture-svg.sh` requires draw.io desktop on `PATH` (or `DRAWIO`);
`render-puml-svgs.sh` and `render-structurizr-svgs.sh` require Docker with the
pinned images. The SVGs are derived artifacts and are never hand-edited.

## Notes

- The site is read-only at runtime (`read_only: true`) with tmpfs for nginx
  cache, PID and logs.
- The raw `.mmd`, `.drawio`, `.puml`, `.dsl` and `.yaml` artifacts are served
  as text along with the rendered tab SVGs.
- The same image build produces the MCP index; see
  [docs-mcp.md](docs-mcp.md).
