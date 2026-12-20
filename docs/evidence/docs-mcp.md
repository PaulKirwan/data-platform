# Documentation MCP verification

- date: 2026-12-12
- index build: `python3 src/alembic_platform/docs/build_index.py`
- unit tests: `python3 -m pytest -q tests/docs/test_docs_mcp.py` → **6 passed**
- container tests: `bash compose/verify/docs/verify-docs.sh` → **10 passed, 0 failed**
- endpoint: `http://127.0.0.1:8087/mcp` (Streamable HTTP, MCP 2026-07-28)

## Index

| Item | Count |
| :--- | :--- |
| Documents | 50 |
| Sections | 496 |
| D4 entities | 95 |
| D4 relationships | 164 |
| Decision records | 25 |
| Data sources | 5 |

The index is a read-only SQLite database with FTS5 sections, the D4
entity/relationship graph, decisions and the secret-free connection catalog.
It is built into the `docs-mcp` image; the server opens it with
`mode=ro`.

## Verified tool surface

`platform_overview`, `search_docs`, `fetch_doc`, `list_docs`,
`get_architecture_entity`, `list_data_sources`, `get_connection_recipe`,
`get_data_product_guide`, `get_decision`.

Verified behaviour:

- `search_docs` ranks user-guide pages above planning/evidence noise by default.
- `fetch_doc` returns a named section and rejects `../` path traversal.
- `get_connection_recipe` returns environment-variable **names** only.
- `get_architecture_entity` resolves
  `SYS-DATA-PLATFORM.CNT-DOCS.CMP-MCP` and its relationships.
- `get_decision` returns DEC-DP-024.
- Resources (`docs://platform/overview`, `docs://connections`,
  `docs://page/...`) and the four onboarding prompts are discoverable.
- The Streamable HTTP smoke test lists tools, searches docs and resolves the
  docs component from inside the compose network.
- The repository `opencode.json` points OpenCode at the endpoint; `opencode mcp
  list` reports `data-platform-docs connected`, and an agent session used the
  tools to read the platform overview, the product guide and the Kafka recipe.

## Security

- Container runs as UID 10001, non-root, with a read-only root filesystem,
  `cap_drop: ALL` and `no-new-privileges`.
- No shell, network, filesystem or SQL tools are exposed.
- The connection catalog contains endpoints and environment-variable names,
  never credential values.
- Loopback-only, no MCP authentication in the reference phase; OAuth/TLS is
  the upgrade path (DEC-DP-018).
