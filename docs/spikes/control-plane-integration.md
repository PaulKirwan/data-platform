# Cross-project control plane integration requirements

- date: 2026-12-19
- counterpart: `../data-platform-control-plane` (`SYS-CONTROL-PLANE`)
- platform model: `EXT-CONTROL-PLANE` (planned external system) with planned
  relationships `REL-CONTROL-PLANE-IDP-01` and `REL-CONTROL-PLANE-UC-01`
  (OTLP ingestion is recorded here as a requirement and is already modelled
  from the control-plane side as `REL-API-DATAPLATFORM-01`)
- status: design requirements recorded; platform-side implementation pending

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
- Current platform limitation: Dex is configured with shared per-service
  clients (`svc-platform`, `svc-serving`, `svc-agents`) and the mockCallback
  connector; `groups` claims and per-product service principals are not yet
  provisioned. The existing Portal/chaos RBAC continues to work until an
  additive platform increment provisions group claims/product clients and
  preserves current roles.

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

- Product deploy service principals need OIDC token exchange and least-privilege
  UC grants scoped to their project/workspace assets, rather than the shared
  `svc-platform` identity.
- UC/Iceberg operations must support contract/classification/DQ metadata and
  record audit/lineage events (with product principal as `executed_as`).
- The platform must expose read-only catalog/lineage/health observations needed
  by control-plane product trust cards (owner/contract, freshness, quality,
  health, OpenLineage provenance).

## 4. Product trust observations

Control-plane trust cards (`CONTRACT-CONTROL-PLANE-PRODUCT-TRUST`) require
platform signals for freshness/last-successful-run, quality/quarantine,
service health and lineage/provenance. The platform-side target is to expose
or emit these from serving/Grafana/OpenTelemetry/OpenLineage/Marquez/Unity
Catalog without giving the control plane write access beyond its adapters.
Missing or stale observations must remain explicit (`unknown`/`stale`), not
coerced to healthy.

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
external node exceeds its density budget). Both modelled flows are `planned`
and linked to this page; no platform runtime behaviour changes solely from
adding the model.
