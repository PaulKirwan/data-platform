# Local Git provider credential seeding and control-plane credentialsRef resolution

- date: 2026-12-21
- scope: `SYS-DATA-PLATFORM.CNT-KEYVAULT.CMP-BROKER`,
  `SYS-DATA-PLATFORM.CNT-DEPLOYMENT`, `DP-T-021`, `DEC-DP-038`
- broker path: `secret://control-plane/git/forgejo/token`
- OpenBao KV v2 path: `secret/data/control-plane/git/forgejo/token`
- token variable: `GIT_FORGEJO_TOKEN` (optional `GIT_GITEA_TOKEN`)

## Behaviour

`scripts/delivery/seed_git_provider_secrets.py` writes configured provider token
environment values to OpenBao KV v2 using the authenticated HTTP API. It never
prints or audits values, skips cleanly when no token is configured, and retries
OpenBao writes before failing closed. Compose service
`git-provider-secret-init` runs the script at stack startup and deployment-api
waits for it. `compose/.env.example` and the Git/CI and Git-managed project
guides document the path.

Control-plane v1.2.9 exposes and persists `credentialsRef` in repository
binding/project source and the Git & Promote form (default
`secret://control-plane/git/forgejo/token`), passes it through proposal, drift,
manifest-sync and canvas-PR operations to `HttpGitProviderClient`, and resolves
only that reference through the authenticated KeyVault broker. Unsafe
references are rejected; unseeded/broker-unavailable operations fail closed
with `secret_unavailable` and redacted errors. `control-plane-up.sh` seeds the
local Forgejo token into OpenBao from `GIT_FORGEJO_TOKEN` before starting the
stack.

## Live verification

| Check | Result |
| :--- | :--- |
| Unit tests (`tests/deployment/test_git_provider_secret_seed.py`, `test_gitci_config.py`) | 5 passed |
| Host tests | 76 passed / 133 skipped (workload/foundation stacks not running) |
| Seed script with no token | skip exit 0: `GIT-PROVIDER-SECRETS-SKIPPED` |
| Deleted live OpenBao secret -> `control-plane-up.sh` | re-seeded `control-plane/git/forgejo/token`; no token printed |
| Control-plane `/health` | `1.2.9`; UI bundle `index-DC3SVuWz.js` |
| Zava Playwright Test 15 | PASS live (Git-integrated project via Forgejo/Woodpecker, 13.3s) |

## Limits

- Production uses secret-manager provisioning/rotation rather than local
  environment placeholders; OpenBao dev mode remains local-only per DEC-DP-030.
- Unseeded provider references intentionally fail closed and require an operator
  to configure the token and run bootstrap.
