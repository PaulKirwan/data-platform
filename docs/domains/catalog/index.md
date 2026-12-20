# Catalog & Governance

OSS Unity Catalog is the Iceberg REST catalog and SQL privilege authority,
backed by its own PostgreSQL metastore (`127.0.0.1:5432`). Dex provides OIDC
identities for services, product principals and operator access. The
provider-neutral KeyVault broker (`127.0.0.1:8205`) resolves `secret://`
references behind OpenBao without exposing secret values.

## Guides

- [Unity Catalog PostgreSQL metastore](guides/uc-postgres.md) — inspect
  catalogs, schemas, tables, grants and credentials read-only.
- [OpenLineage and Marquez](guides/lineage.md) — Spark job/dataset/run lineage.
- [Control plane integration](../../evidence/control-plane-integration.md) —
  cross-project identity, trust observations and secret boundaries.

## Governance boundaries

- Service principals (`svc-platform`, `svc-serving`, `svc-agents`,
  `svc-control-plane`, `woodpecker-demo`, product deploy/runtime identities)
  obtain short-lived tokens through Dex; credentials stay in git-ignored env
  files or secret references.
- Unity Catalog authorization is active; anonymous catalog access fails closed.
- Project code and manifests never live in the core repos; deployment tokens are
  scoped to project + environment + action.

## Architecture

- [Unity Catalog](../../architecture/L3-uc.md) ·
  [Lineage Service](../../architecture/L3-lineage.md) ·
  [Delivery and Git/CI](../../architecture/L3-deployment.md)
