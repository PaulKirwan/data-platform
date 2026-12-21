# Local Git/CI testbed (Forgejo + Woodpecker)

The platform includes a loopback-only Git/CI testbed in the dedicated `gitci`
compose profile. It is for verifying project-repository workflows; project code
and manifests live in a separate demo repository, never in the core repos.

## Services

| Service | Address | Notes |
| :--- | :--- | :--- |
| Forgejo | <http://forgejo.localhost:13030> (bound on `127.0.0.1:13030`) | Git hosting, PRs, REST API; SSH `127.0.0.1:13031` |
| Woodpecker server | <http://127.0.0.1:13032> | Pipeline server/UI; Forgejo OAuth sign-in uses `forgejo.localhost:13030` |
| Forgejo/Woodpecker DB | internal | PostgreSQL 16.9-backed durable state under `data/` |
| Woodpecker agent | internal | Docker runner — **root-equivalent host access, local-only** |

Pinned versions: Forgejo `12.0.0`, Woodpecker server/agent `v3.21.0`. State is
bind-mounted under `data/forgejo*`, `data/woodpecker-*`; generated local OAuth
values live in git-ignored `.cache/gitci/woodpecker.env`.

## Start and verify

```bash
# Full automated setup + demo pipeline run + cleanup checks
python3 scripts/delivery/gitci_e2e.py

# Or start the services directly
docker compose -f compose/docker-compose.yml --profile gitci --profile apps --profile compute --profile keyvault up -d forgejo woodpecker-server woodpecker-agent
```

The script provisions a Forgejo admin user, OAuth application and the separate
`gitci-admin/demo-project` repository, signs in to Woodpecker, configures
repository secrets, pushes the project contract and pipeline template, waits for
the merge pipeline to deploy `platform.dev_demo_orders.orders`, and verifies the
table through Unity Catalog. No tokens are printed.

## External OAuth URL and internal clone URL

Forgejo and Woodpecker redirect browsers to the external loopback alias
`http://forgejo.localhost:13030` for OAuth sign-in, never the internal compose
hostname. `forgejo.localhost` resolves to loopback in browsers and to the
`forgejo` service inside the Woodpecker server through a compose network alias.
Forgejo still advertises repository clone URLs on that external URL; Woodpecker
steps run `GIT_CONFIG_*` URL rewrites (`WOODPECKER_ENVIRONMENT`) so the
git plugin clones over the internal `forgejo:13030` service address. Set
`FORGEJO_PUBLIC_URL` to override the external origin consistently for Forgejo,
Woodpecker, the Portal links and the clone rewrite.

## Demo project boundary

- Demo repo: `gitci-admin/demo-project` (owned by the local testbed).
- Project desired state: `project.yaml` in that external project repo.
- Pipeline: copy `templates/project/woodpecker.yaml` to `.woodpecker.yaml`;
  repository secrets `deployment_client_id` and `deployment_client_secret`
  carry the scoped pipeline principal (e.g. `woodpecker-demo`).
- Pipeline calls `python3 -m alembic_platform.deployment.cli`; deployment
  logic stays out of pipeline YAML.

## Security and cleanup

The Docker runner mounts `/var/run/docker.sock` and is root-equivalent on the
host. It must remain loopback-only and confined to the local `gitci` profile; a
rootless/isolated runner is a hardening follow-up. Never put real tokens in
Git, docs, manifests or the demo repository. Stop the profile with:

```bash
docker compose -f compose/docker-compose.yml --profile gitci down
```

## Related pages

- [Git-managed projects](git-managed-projects.md)
- [Platform Deployment API](deployment-api.md)
- [Control plane architecture](control-plane/index.md)

## Control-plane Git provider credentials

Local Git integration requires the control-plane KeyVault broker to resolve a
Forgejo token at `secret://control-plane/git/forgejo/token` (OpenBao KV v2 path
`secret/data/control-plane/git/forgejo/token`). Set `GIT_FORGEJO_TOKEN` in the
git-ignored local env before starting the stack; `git-provider-secret-init`
seeds that reference from the environment without printing the value and
skips cleanly when unset. The control-plane Bind repository form also accepts
an explicit `credentialsRef` (default
`secret://control-plane/git/forgejo/token`); proposals fail closed with
`secret_unavailable` until the referenced secret exists.
