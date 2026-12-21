# Delivery & Deployment

This domain covers how project desired state reaches Alembic environments and
how the control plane governs changes. Project repositories and pipelines stay
external to the core repositories.

## Guides

- [Platform Deployment API](deployment-api.md) — environment routing, scoped
  OIDC authorization, immutable versions, plan/apply/rollback, provenance and
  secret references.
- [Local Git/CI testbed](git-ci.md) — loopback-only Forgejo and Woodpecker
  services, demo project repository and verification scripts.
- [Git-managed projects](git-managed-projects.md) — project contract/config in a
  repository pipeline calls the Deployment API on merge/tag.
- [UI-managed projects](ui-managed-projects.md) — immutable project versions,
  promotion diffs, separation-of-duties approval and rollback in the control
  plane.
- [Platform Portal, chaos API and control plane](guides/control-plane.md) —
  distinguish the platform portal/chaos operations surface from the separate
  Alembic Control Plane application.
- [Control plane architecture](../delivery/control-plane/index.md) — published
  D4 architecture, decisions, threat model and runbooks for the sibling
  `data-platform-control-plane` repository.

## Local services and profiles

| Service | Address | Profile | Purpose |
| :--- | :--- | :--- | :--- |
| Deployment API | `127.0.0.1:8206` | `apps` | Plan/apply/rollback desired state per logical environment |
| Deployment PostgreSQL | internal (`deployment-db`) | `apps` | Idempotency, immutable versions, plans and audit state |
| Forgejo | `forgejo.localhost:13030` (bound on `127.0.0.1:13030`), SSH `13031` | `gitci` | Local Git forge for the demo/testbed |
| Woodpecker server | `127.0.0.1:13032` | `gitci` | Pipeline UI/server |
| Woodpecker agent | internal | `gitci` | Docker runner; **root-equivalent and loopback-only** |
| Alembic Control Plane | `127.0.0.1:8100` API, `8101` UI | separate repo compose | Governance, Git proposals and UI promotion |

Environment targets and OIDC scopes live in `config/deployment/deployment.yaml`.
Credentials are `secret://platform/deployment/<env>/credentials` references
resolved through the KeyVault broker; manifests contain environment names only.

## End-to-end verification

```bash
# Platform Git/CI pipeline -> Deployment API -> develop table
python3 scripts/delivery/gitci_e2e.py

# Dual workflow drill from the sibling control-plane repository
python3 ../data-platform-control-plane/scripts/control-plane-git-e2e.py
```

The scripts create temporary projects/tables, print no tokens, and clean up
their temporary resources. See [Architecture: Delivery and Git/CI](../../architecture/L3-deployment.md).
