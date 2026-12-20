# Platform Deployment API

The Platform Deployment API (`SYS-DATA-PLATFORM.CNT-DEPLOYMENT`) is the single
environment-aware target for project deployments. It hosts the shared
planner, policy, trust gate and adapters extracted from the control-plane
deployer, so Git pipelines and control-plane UI promotion share one audited
contract.

## Endpoints and contract

- Service: `http://127.0.0.1:8206` (loopback-only, compose profile `apps`).
- OpenAPI contract: [`contracts/delivery/deployment-api.openapi.yaml`](https://github.com/PaulKirwan/data-platform/blob/main/contracts/delivery/deployment-api.openapi.yaml).
- Environment registry schema:
  [`contracts/delivery/deployment-environment.schema.json`](https://github.com/PaulKirwan/data-platform/blob/HEAD/contracts/delivery/deployment-environment.schema.json).
- Health: `GET /health`; project versions and `POST /api/v1/environments/{environment}/deployments` support `plan`, `apply` and `rollback` with idempotency keys and plan-hash binding.

## Environments

`config/deployment/deployment.yaml` defines `develop`, `uat` and `production`.
Each environment resolves a catalog/schema prefix, topic prefix, target
endpoints and a credential reference:

```text
secret://platform/deployment/<environment>/credentials
```

The Deployment API resolves that reference through the KeyVault broker
(`http://keyvault-broker:8205`). Project manifests must use logical environment
names only; inline secrets, bearer tokens and credential-like fields are
rejected fail-closed. The local reference seeds loopback placeholder credentials
in `deployment-secret-init`.

## Authentication and authorization

Requests require a Dex OIDC bearer token whose subject/audience maps to a
configured principal in `config/deployment/deployment.yaml` plus optional
`deployment_scopes` claims. Scopes grant `project`, `environment` and `action`
(`read`, `plan`, `apply`, `rollback`, `version.write`) combinations. Cross-project
and cross-environment access is denied and audited. For example:

- `svc-control-plane` — UI-managed promotion through the control plane.
- `woodpecker-demo` — local demo pipeline scoped to `demo-project`.
- `product-orders-deploy` — a project deploy principal limited to its project.

Never put client secrets in manifests, docs, browser code or Git. Local
placeholders live in git-ignored env files and OpenBao/broker provisioning.

## Plan, apply and rollback semantics

- **Immutable versions:** desired-state snapshots are stored with an immutable
  reference/hash; UI-managed projects promote stored versions, Git pipelines
  submit desired state with source provenance.
- **Deterministic plans:** the planner computes a canonical plan and plan hash
  over desired vs observed state. Applying with a stale or mismatched plan hash
  fails closed.
- **Idempotency:** repeated requests with the same idempotency key return the
  recorded result instead of duplicating work.
- **Provenance:** source provider, repository, commit SHA and pipeline run are
  recorded with the deployment and audit trail.
- **Rollback:** reverses applied actions in dependency-safe order; the engine
  skips later all-`noop` applications when selecting a reversible deployment.

## CLI for project pipelines

Use the reusable CLI from a project pipeline or host shell:

```bash
python3 -m alembic_platform.deployment.cli --help
```

Typical pipeline invocation (see `templates/project/woodpecker.yaml`):

```bash
python3 -m alembic_platform.deployment.cli \
  --config project.yaml \
  --project demo-project \
  --workspace demo-workspace \
  --environment develop \
  --action apply \
  --provider forgejo \
  --repository gitci-admin/demo-project \
  --commit "$CI_COMMIT_SHA" \
  --pipeline-run "$CI_PIPELINE_NUMBER"
```

The CLI obtains a short-lived OIDC client-credentials token from
`DEX_TOKEN_URL` and never prints tokens or secrets.

## Security and verification

- Secret references resolve through the broker; audit, telemetry and logs
  contain no credential values.
- Scoped authorization is fail-closed; wrong environment/project/action is
  rejected.
- Verification: `tests/deployment/test_deployment_api.py`; live testbed and
  promotion drills via [`gitci_e2e.py`](../../../scripts/delivery/gitci_e2e.py)
  and the control-plane dual-workflow script.
