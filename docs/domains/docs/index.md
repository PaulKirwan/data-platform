# Documentation & Developer Experience

The documentation site and documentation MCP are built from this repository's
docs and D4 sidecar, so the human site and agent knowledge cannot drift.

## Guides

- [Connect an agent to the documentation MCP](guides/mcp.md) — endpoint, client
  setup, tools and troubleshooting.
- [Platform overview](../../start/platform-overview.md) · [Getting started](../../start/getting-started.md)
- [Agent coding standards](../../reference/standards/agent-coding-standards.md)

## How the site is organized

- **Start pages** under `docs/start/` cover getting started, products,
  building products and troubleshooting.
- **Domain pages** under `docs/domains/` group guides, operations and
  architecture links for each logical platform domain.
- **Connections** under `docs/connecting/` hold the cross-domain connection
  matrix, DBCode setup and secret-free `sources.yaml` catalog.
- **Branding:** the site header and favicon use the Alembic platform logo from
  `docs/assets/alembic-logo.png`, shared with the Platform Portal and
  control-plane brand.
- **Architecture** under `docs/architecture/` is compiled from
  `system.arch.yaml` by D4; never edit generated diagrams or pages by hand.
- **Control plane** architecture is published from the sibling
  `data-platform-control-plane` repository into
  [`docs/domains/delivery/control-plane/`](../delivery/control-plane/index.md)
  via a checked-in generated snapshot with provenance and drift checking.
- **Reference**, **planning**, **evidence** and **decisions** hold the version
  matrix, standards, plans, verification evidence and append-only decision log.

Build and verify locally:

```bash
bash scripts/docs/build-docs.sh
bash compose/verify/docs/verify-docs.sh
```

## Architecture

- [Documentation Site](../../architecture/L3-docs.md)
