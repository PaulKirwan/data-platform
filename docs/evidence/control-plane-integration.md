# Cross-project control plane integration requirements

- date: 2026-12-19
- counterpart: `../data-platform-control-plane` (`SYS-CONTROL-PLANE`)
- platform model: `EXT-CONTROL-PLANE` (planned external system) with planned
  relationships `REL-CONTROL-PLANE-IDP-01` and `REL-CONTROL-PLANE-UC-01`
  (OTLP ingestion is recorded here as a requirement and is already modelled
  from the control-plane side as `REL-API-DATAPLATFORM-01`)
- status: local reference integration delivered (Dex users/groups/PKCE client + product service-principal clients, UC provisioning, control-plane v0.4.0 base working lifecycle verified end to end); OTLP dashboards, automated trust/lineage feed, production IdP federation and OpenBao hardening remain follow-ups

The multi-product control plane lives in its own repository with its own D4
sidecar (`SYS-CONTROL-PLANE`, see
`../data-platform-control-plane/docs/planning/control-plane-plan.md`). This
page records the requirements that live in the data-platform project so both
projects can evolve independently without losing the integration contract.

## 1. OIDC identity, security groups and product service principals

`REL-CONTROL-PLANE-IDP-01` — the control plane validates OIDC JWTs through
JWKS and authorizes through **security groups carried as OIDC claims** mapped
to versioned project profiles. Requirements on the platform IdP:

- Expose OIDC discovery and JWKS (`/keys`) for the control-plane audience.
- Human user login must produce a `groups` (security-group) claim whose
  groups align with control-plane project-profile bindings (for example
  `platform-viewers`, `product-builders`, `product-deployers`,
  `platform-approvers`, `platform-admins`).
- Product-aligned service principals must be issuable per product and purpose
  (a product may have multiple principals, e.g. deploy/runtime/serve), with
  client-credentials tokens carrying the same security-group claim model and
  scoped audiences/scopes.
- **Implemented in the local reference:** Dex enables the local password DB
  with static reference users carrying `groups` claims (`alice` builder, `bob`
  deployer, `carol` approver, `viewer` viewer; password `password` is a
  loopback-only placeholder), a public `control-plane` client for
  Authorization Code + PKCE (redirect `http://127.0.0.1:8101/callback`), and
  per-product client-credentials clients (`product-orders-*`,
  `product-catalog-*`, `product-analytics-*`) whose tokens carry
  `clientCredentialsClaims.groups` (`product-deployers`/`product-runtimes`).
  Existing `svc-platform`, `svc-serving`, `svc-agents` and Portal/chaos RBAC
  are preserved. Production workstation IdP federation and dynamic product
  client onboarding remain follow-ups.

## 2. Observability and audit ingestion

OTLP ingestion is already modelled from the control-plane side as
`REL-API-DATAPLATFORM-01`; this section records the platform-side collector
requirement. Control-plane API/deployer emit OTLP/HTTP logs, metrics, traces
and `kind=audit` events to the platform collector:

- Collector must accept OTLP/HTTP for control-plane resource attributes
  (`service.name`, `d4.arch_id`, control-plane correlation IDs) and route to
  `telemetry.live.{logs,metrics,traces,audit}` as today.
- Redaction processor continues to scrub secrets/credentials; control-plane
  attributes carry `initiator`/`executed_as` subjects and kinds, not tokens.
- Dashboards/alerts need control-plane request/auth-denial, deployment
  plan/apply/rollback, workflow/task and adapter error views.

## 3. Unity Catalog/Iceberg database adapter

`REL-CONTROL-PLANE-UC-01` — the first deployment adapter plans and provisions
database assets through Unity Catalog and Iceberg REST:

- **Implemented in the local reference:** `compose/init/governance/provision-uc-authz.sh`
  creates UC users for product deploy/runtime principals via their Dex subjects
  and grants catalog privileges (no shared `svc-platform` credentials for
  product deployments). The control plane exchanges product-principal Dex
  tokens at `/api/1.0/unity-control/auth/tokens`, creates Iceberg
  namespaces/tables via `/api/2.1/unity-catalog/iceberg`, applies governance
  properties and runtime SELECT grants, and drops tables/empty namespaces on
  rollback. Finer per-schema scoping and automated read-only trust/lineage
  observation feeds remain `DP-T-007` follow-ups.

## 4. Product trust observations

Control-plane trust cards (`CONTRACT-CONTROL-PLANE-PRODUCT-TRUST`) require
platform signals for freshness/last-successful-run, quality/quarantine,
service health and lineage/provenance. The local reference drill publishes
timestamped observations through `POST /api/v1/trust/snapshots` and verifies
explicit `trusted`/`fresh` vs fail-closed statuses. An automated platform-side
read-only feed from serving/Grafana/OpenTelemetry/OpenLineage/Marquez/Unity
Catalog remains a `DP-T-007` follow-up; missing or stale observations must stay
explicit (`unknown`/`stale`), never coerced to healthy.

## 5. Isolation and future deployment targets

Logical security isolation per project/workspace is the starting model.
Platform-side runtime targets (multiple Kubernetes clusters or similar) will
later be represented as control-plane `DeploymentTarget` references; this
page records the requirement now so platform credentials, service principals
and observability metadata remain target-scoped.

## Sidecar additions

The platform sidecar models the future consumer as an external system:

- `EXT-CONTROL-PLANE` — separate multi-product asset/deployment control plane.
- `REL-CONTROL-PLANE-IDP-01` — planned OIDC/security-group flow to
  `SYS-DATA-PLATFORM.CNT-IDP.CMP-OIDC`.
- `REL-CONTROL-PLANE-UC-01` — planned Unity Catalog/Iceberg REST database
  adapter flow to `SYS-DATA-PLATFORM.CNT-UC.CMP-RESTAPI`.

The OTLP ingestion requirement is recorded here and modelled on the
control-plane side as `REL-API-DATAPLATFORM-01`; a platform-side relationship
can be added when the telemetry L3 view is split/budgeted (adding another
external node exceeds its density budget). `REL-CONTROL-PLANE-IDP-01` and
`REL-CONTROL-PLANE-UC-01` are now `active` with `plan_refs` to this page and
the platform planning tasks; OTLP collector dashboard/redaction tests remain
`DP-T-006`.

## 6. Control-plane Stage 2 substrate interface (delivered in control-plane v0.2.0)

The control-plane repository now ships its Stage 0-2 baseline under
`src/control_plane/` with contracted/proven endpoints that platform integration
work can target:

- **Projects, workspaces and assets:** `/api/v1/projects`,
  `/api/v1/projects/{projectId}/workspaces`,
  `/api/v1/workspaces/{workspaceId}/assets`, `/api/v1/assets/{assetId}` with
  server-side OIDC security-group/project-profile RBAC and optimistic
  concurrency (`If-Match` asset version).
- **Product trust cards and snapshots:** `/api/v1/catalog/assets` and
  `/api/v1/catalog/assets/{assetId}` expose explicit owner/contract/version,
  classification, lifecycle, freshness (`fresh`/`stale`/`unknown`),
  quality (`passing`/`failing`/`unknown`), health
  (`healthy`/`degraded`/`unhealthy`/`unknown`), trust status
  (`trusted`/`trusted-with-warnings`/`untrusted`/`draft`), lineage/provenance
  and publish/deploy gate decisions. Platform observers can publish timestamped
  observations to `POST /api/v1/trust/snapshots` using a product service
  principal with `database.write` (or a builder with `asset.write`); missing or
  stale observations remain explicitly unknown/stale rather than healthy.
- **Git deployability:** `/api/v1/project-syncs` imports declarative
  `Project` manifests at a pinned 40-character commit SHA with provenance;
  `/api/v1/git/webhooks/{provider}` accepts only HMAC-SHA256 signed,
  replay-protected webhooks for registered repository connections and only
  enqueues a commit-pinned sync; canvas edits export a validated manifest as
  a reviewable pull request. Credentials stay environment/secret-store
  references only.
- **Workflow engine:** Flowable Open Source 8.0.0 approval/lifecycle workflows
  use Git-versioned BPMN definitions under `src/control_plane/workflow/`
  (approved subset validation), with `/api/v1/workflows/definitions`,
  `/api/v1/workflows/tasks` and task completion via the control-plane API.
  Apply/rollback requests fail closed on engine outage without auto-approval;
  initiator/executed-as identity, rationale and process-definition version are
  audited and correlated to deployment/audit IDs.
- **Metadata and audit:** versioned PostgreSQL schema (`postgres:16.9`) with
  forward/rollback migrations, append-only `audit_events`, trust snapshots and
  deployment/Git/workflow correlation; reference compose stack in
  `iac/compose.yaml` pins PostgreSQL 16.9 and Flowable OSS 8.0.0.

Remaining platform-side work for this integration remains as recorded in
sections 1-4 above: Dex security-group claims and per-product service
principals, collector ingestion/dashboards for control-plane OTLP/audit
signals (including `trust.snapshot.*`/workflow/deployment metrics), and
Unity Catalog/Iceberg REST product-principal grants plus read-only
trust/lineage observation feeds. These remain additive follow-ups; no
platform runtime configuration changes are implied by the control-plane
release itself.

## 7. KeyVault broker boundary (OpenBao behind provider-neutral broker)

The control plane resolves credential references only through the platform
keyvault broker sidecar (`DEC-DP-030`, `docs/evidence/keyvault-broker.md`), never
via direct OpenBao/provider SDK access. The broker exposes
`POST /v1/secrets/resolve` for `secret://<path>` references; callers
authenticate with OIDC tokens and are constrained by client/group allowlists
and path-prefix scoping (control-plane references use the `control-plane/`
namespace). OpenBao 2.7.4 is the first backend behind a swappable provider
adapter, reachable only on the internal platform network. This lets the
platform replace OpenBao with another keyvault provider without changing the
control plane or application clients.

## 8. Base working control-plane local reference (delivered 2026-12-19)

The platform-side identity and Unity Catalog integration now supports a base
working control plane end to end:

- **Dex (`CNT-IDP`):** local reference static users with project-profile
  `groups` claims and password/auth-code support, public `control-plane` PKCE
  client, and product service-principal clients with client-credentials group
  claims (`iac/catalog/dex/config.template.yaml`, `iac/catalog/dex/entrypoint.sh`,
  `compose/.env.example`). Local values are loopback placeholders only.
- **Unity Catalog (`CNT-UC`):** `compose/init/governance/provision-uc-authz.sh` creates UC
  identities/grants for `svc-platform`, `svc-serving`, `svc-agents` and the
  product deploy/runtime clients; `compose/verify/governance/verify-idp.sh` verifies discovery,
  Dex tokens, human groups claim, product group claim, UC enforcement, token
  exchange and catalog reads.
- **Control plane side:** sibling repository `../data-platform-control-plane`
  v0.4.0 provides service-principal registration, deterministic plan/apply/
  rollback, Flowable 8.0.0 approval tasks, React/TypeScript UI, a durable
  bootstrap, and a repeatable drill (`scripts/control-plane-e2e.py`). It joins
  the external `data-platform_default` network and uses the platform Dex
  issuer/JWKS, UC token-exchange endpoint and Iceberg REST endpoint.

Verification performed on 2026-12-19 against this running platform stack:

- `python3 -m pytest -q --ignore=tests/docs/test_docs_mcp.py`: **75 passed, 109
  skipped** including new Dex/control-plane config tests.
- `bash compose/init/governance/provision-uc-authz.sh`: **18 passed, 0 failed** (existing
  platform identities plus six product service principals).
- `bash compose/verify/governance/verify-idp.sh`: **9 passed, 0 failed** including human groups
  token and product `product-deployers` group claim.
- Live control-plane drill: created project/workspace/two service principals/
  two linked governed tables, planned and applied through Flowable approval as
  `product-orders-runtime`, verified UC governance properties and runtime
  SELECT grants, recorded a trusted/fresh trust card, approved rollback and
  verified tables + empty namespace were removed, then deleted project
  metadata (`E2E-OK`). Browser-style OIDC Authorization Code + PKCE login
  through Dex to the control-plane callback and API auth was also verified.

Remaining follow-ups are tracked in `docs/planning/tasks.md`: OTLP collector
control-plane ingestion/dashboards and OpenBao production hardening
(`DP-T-006`), automated read-only trust/lineage observation feed and finer
per-schema principal scoping (`DP-T-007`), production workstation IdP
federation, and data-platform D4 v2.9.0 adoption (`DP-T-008`).
