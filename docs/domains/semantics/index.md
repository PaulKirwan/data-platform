# Semantics & Analytics

This domain combines the governed semantic layer and BI surfaces:

- **Apache Ossie semantic models** under
  `src/alembic_platform/semantics/models/` define datasets, metrics,
  dimensions and contracts; the semantic API validates and serves them.
- **Ontology layer** harvests catalog metadata, semantic models and a
  Git-reviewed curation manifest into a queryable graph for agents.
- **Cube Core** (`127.0.0.1:14000`, SQL `127.0.0.1:15432`) serves the BI
  semantic layer over Trino; **Metabase** (`127.0.0.1:13001`) provides
  dashboards and questions over Cube.

## Guides

- [Cube Core and Metabase](guides/cube-metabase.md) — start, model, reports, AI
  gateway, backup/restore and verification.
- [Building products](../../start/building-products.md) — from a governed table
  to a data product contract and BI/model surface.

## Operations and verification

- Initialise Metabase with `compose/init/analytics/setup-metabase.sh`; create
  reports with `compose/init/analytics/setup-metabase-reports.sh`.
- Verify with `compose/verify/semantics/verify-cube-metabase.sh` and
  `compose/verify/semantics/verify-metabase-ai.sh`.

## Architecture

- [Semantic Layer](../../architecture/L3-semantic.md) ·
  [Cube Core](../../architecture/L3-cube.md) ·
  [Metabase](../../architecture/L3-metabase.md)
