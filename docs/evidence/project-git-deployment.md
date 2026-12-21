# Project repositories, Git/CI testbed and the platform Deployment API

- date: 2026-12-20
- decision: `DEC-DP-031`
- status: implemented (`EWP-DP-PHASEE-01`, `DEC-DP-032`); platform Deployment API + Forgejo/Woodpecker gitci testbed + control-plane Git proposal/promotion flows delivered
- model: `SYS-DATA-PLATFORM.CNT-SOURCECONTROL`,
  `CNT-CICD`, `CNT-DEPLOYMENT` and their components/relationships
- related: [`control-plane-integration.md`](control-plane-integration.md),
  [`../planning/plan.md`](../planning/plan.md)

## Purpose and boundary

Data-platform projects are products with their own lifecycle. Each project
lives in **its own repository with its own deployment system**; project code and
project manifests are never added to the `data-platform` or
`data-platform-control-plane` repositories. Those two are core system repos:

- `data-platform` is the runtime and data plane (catalog, streaming, compute,
  observability, platform apps).
- `data-platform-control-plane` is the design, governance and catalog UI plus
  its approval/audit state.

The boundary for this increment:

| Concern | Owner |
| :--- | :--- |
| Project source code and project deployment pipeline | Project repository and its CI/CD |
| Design, catalog, governance, approvals, audit | Control plane |
| Committing design proposals to a project repository | Control plane (Git client) |
| Applying managed resources to an environment | Platform Deployment API (target), called by the project pipeline or by UI promotion |
| Environment definitions, credentials, adapter routing | Data platform (secret broker + Deployment API) |

The control plane **connects to** project repositories and commits changes. It
does not operate project deployment. The platform must let a Git-based system
deploy to it, and must also support a project without Git by promoting
immutable versions between environments in the UI.

## Project modes

1. **`git-managed`** - the project has a repository and a pipeline. The control
   plane proposes changes (branch + commit + pull request) and displays
   commit/pipeline status. Deployment is executed by the project pipeline,
   which calls the platform Deployment API. Promotion between `develop`,
   `uat` and `production` is driven by the project's Git workflow, tags and
   environment protections.
2. **`ui-managed`** - the project has no repository. The control plane stores
   immutable versioned desired-state snapshots and offers an explicit
   promotion flow: select a source-environment version, review the diff,
   approve, then apply it to the target environment through the same
   Deployment API. Rollback promotes/restores a prior version.

Both modes converge on the same platform deployment contract, so audit,
provenance and authorization stay consistent.

## What the control plane has today

- A `Project` manifest contract (`contracts/project-manifest.schema.json`)
  covering project profile, service principals, workspaces, assets and links.
- Inbound manifest sync: `POST /api/v1/project-syncs` resolves a ref to a
  pinned commit SHA, validates and imports the manifest transactionally.
- Signed `push`/`pull_request` webhook intake that records deliveries and
  queues a `git_syncs` row.
- A canvas pull-request export method with no API route or UI, and a Git
  provider adapter whose PR call does not create the branch or commit.
- An internal deployment engine (planner, trust gates, Flowable approval,
  Unity Catalog/Kafka/Grafana adapters) configured against one set of target
  endpoints.

Gaps relative to the new boundary are tracked in `DP-T-013` (control-plane
Git client and promotion UI) and `DP-T-012` (platform Deployment API).

## Local testbed: existing OSS choices

The current stack has no Git forge and no pipeline runner. Use existing
products rather than building a bespoke Git/CI system.

| Option | Role | Fit for this testbed |
| :--- | :--- | :--- |
| **Forgejo + Woodpecker CI** (recommended) | Git hosting, PRs, webhooks, REST API; Woodpecker server + Docker runner for pipelines | Lightweight, open source, Docker-native, good Forgejo/Gitea integration, secrets and pipeline YAML; runs comfortably beside the existing stack |
| Forgejo + Forgejo Actions runner | Git hosting plus GitHub Actions-compatible runner | Fewer products, but Actions compatibility is a subset and must be verified against the pinned version |
| Gitea + act_runner | Git hosting plus Actions runner | Similar to Forgejo; choose by governance/licensing preference |
| GitLab CE + GitLab Runner | Git hosting and mature CI | The control plane already has a GitLab adapter, but GitLab CE is heavy for a laptop already running Spark, Kafka and Supabase |
| Jenkins + Forgejo | General CI with a Git host | Flexible but plugin-heavy and more operational overhead |
| Argo CD / Flux / Tekton | Kubernetes GitOps/CI controllers | This testbed is Docker Compose, not Kubernetes; would require introducing a cluster |

Recommended testbed increment: **Forgejo** as the local Git forge and
**Woodpecker CI** (server + Docker runner) as the pipeline runner, both
loopback-only, in a dedicated compose profile, with PostgreSQL storage, Dex
OIDC clients and OpenBao secret references. Keep the runner local-only: a
Docker runner with host Docker access is root-equivalent and must never be
exposed beyond the laptop.

### Pipeline portability

Project pipelines will differ in the real world (GitHub Actions, GitLab CI,
Woodpecker). Keep deployment logic out of pipeline YAML by providing a small
**platform deployment client/CLI**:

```text
project repository pipeline (Woodpecker locally; GitHub Actions/GitLab CI elsewhere)
        │  CLI or HTTP, short-lived OIDC/service-principal token
        ▼
Platform Deployment API (environment-aware)
        │  develop | uat | production -> target + credentials
        ▼
Unity Catalog/Iceberg · Kafka/Apicurio · Grafana · other adapters
```

## Platform Deployment API (planned `CNT-DEPLOYMENT`)

Proposed surface (contract to be written before implementation):

- `POST /api/v1/environments/{environment}/deployments`
- Request fields:
  - `projectId`, `workspaceId`
  - `environment`: `develop` | `uat` | `production`
  - `action`: `plan` | `apply` | `rollback`
  - desired state, or an immutable reference to the project manifest/version
  - `source`: provider, repository, commit SHA, pipeline run ID
  - `idempotencyKey`
- Authentication: Dex OIDC bearer token from a project-scoped service
  principal or CI federation; authorization is scoped to project + environment
  and fails closed for cross-project or cross-environment access.
- Behaviour:
  - validate the manifest/contracts and compute a deterministic plan;
  - apply idempotently, record plan hash, source commit, environment, actor,
    result and audit events;
  - support synchronous status or an asynchronous callback for pipelines.
- Reuse the existing planner/policy/adapter code from the control-plane
  deployer by moving or sharing it with the platform; do not maintain two
  deployment engines.

### Environment model

The testbed runs one stack, so start with **logical environments** mapped to
environment-specific targets and namespaces:

| Environment | Typical target |
| :--- | :--- |
| `develop` | developer catalog/schema, prefixed topics, dev dashboards |
| `uat` | acceptance catalog/schema, prefixed topics, UAT dashboards |
| `production` | production catalog/schema, production topics/dashboards |

Targets, credentials and adapter endpoints resolve through the secret broker;
they never appear in project manifests. Physical stack isolation can replace
logical targets later without changing the project contract.

## Plan

### DP-T-011 - Local Git forge and CI testbed

- Add Forgejo and Woodpecker (server + runner) to the local compose stack,
  loopback-only, with durable state, PostgreSQL, Dex OIDC and OpenBao secrets.
- Create a separate demo project repository (not a core system repo) with a
  pipeline that calls the Deployment API on merge.
- Pin versions in `docs/reference/versions.md`, add verification, document runner
  security.

### DP-T-012 - Platform Deployment API

- **Implemented boundary (`DEC-DP-032`):** the deployer/shared engine lives in
  `data-platform` (`src/alembic_platform/deployment/engine`) with planner, policy and adapters;
  Git pipelines submit project contract/config plus provenance; UI-managed
  projects deploy immutable platform-held versions through the same API.
- Add environment routing, target/secret references
  (`secret://platform/deployment/<env>/credentials`), idempotent
  plan/apply/rollback, scoped OIDC authentication, authorization, provenance
  and audit/telemetry. Contracts:
  `contracts/delivery/deployment-api.openapi.yaml` and
  `contracts/delivery/deployment-environment.schema.json`.
- Tests: wrong environment denied, stale plan rejected, replay/idempotency,
  secret redaction, safe rollback.

### DP-T-013 - Control-plane Git client and promotion UI (handoff)

- Repository binding per project; Forgejo/Gitea provider support; real branch,
  commit and pull-request operations; proposal API and UI.
- `git-managed` and `ui-managed` modes; UI promotion for non-Git projects;
  PR/pipeline status and drift display.
- The control plane does not execute project deployment.

### DP-T-014 - End-to-end dual-workflow verification

- 1) UI design -> commit/PR in project repo -> pipeline -> Deployment API ->
  environment.
- 2) IDE edit -> PR/merge -> pipeline -> Deployment API -> environment.
- 3) UI-managed promotion from `develop` to `uat`/`production`.
- Add a reusable deployment CLI and pipeline template for real project repos.

## Open decisions

- Whether the control plane commits directly to a branch or always opens a PR
  (recommended: always a PR; direct commits to protected branches are blocked).
- Whether a deployment is allowed only from a merged protected-branch commit
  (recommended: yes for `uat`/`production`; PR previews may run plan only).
- How UI-managed versions are hashed and retained, and whether they reuse the
  Git manifest model.
- Whether the platform Deployment API is a separate compose service or part of
  the existing serving app.

## Implementation delivered

- **Platform Deployment API / shared engine (`CNT-DEPLOYMENT`):**
  `src/alembic_platform/deployment/` hosts the shared planner/policy/adapters engine extracted
  from the control-plane deployer, environment router (catalog/schema/topic
  prefixes and `secret://platform/deployment/<env>/credentials` via the
  KeyVault broker), scoped OIDC authorization (`config/deployment/deployment.yaml` plus
  `deployment_scopes` claim support), immutable project versions, idempotent
  plan/apply/rollback with plan-hash binding, provenance and audit records.
  Contracts: `contracts/delivery/deployment-api.openapi.yaml`,
  `contracts/delivery/deployment-environment.schema.json`; compose services
  `deployment-db`, `deployment-secret-init`, `deployment-api` (loopback
  `127.0.0.1:8206`).
- **Local Git/CI testbed (`gitci` profile):** Forgejo 12.0.0 + PostgreSQL,
  Woodpecker server/agent v3.21.0 loopback-only (`forgejo.localhost:13030` bound on
  `127.0.0.1:13030`, `127.0.0.1:13032`), external OAuth redirect URL and internal
  clone rewrite via `WOODPECKER_ENVIRONMENT`, Dex clients (`svc-control-plane`, `woodpecker-demo`,
  `forgejo`, `woodpecker`), OpenBao-seeded deployment credential references,
  and a separate `gitci-admin/demo-project` repository with a Woodpecker
  pipeline template (`templates/project/woodpecker.yaml`) calling the
  reusable `python -m alembic_platform.deployment.cli` tool.
- **Verification:** `scripts/delivery/gitci_e2e.py` provisions the testbed and runs a
  pipeline on merge that deploys a demo Unity Catalog table through the
  Deployment API; the control-plane dual-workflow drill and UI-managed
  promotion drill are recorded in the control-plane evidence (`EVD-DP-PHASEE-*`).
  The Woodpecker Docker runner is root-equivalent and loopback-only; rootless
  runner isolation remains a hardening follow-up.
