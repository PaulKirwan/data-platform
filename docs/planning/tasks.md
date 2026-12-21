# Tasks: PLAN-DP-01

**Related:** [Plan](plan.md) · [Progress log](progress.md) · [Status](status.md) · [Generated tickets](tickets.md) · [Decisions](../decisions.md)

**Status:** in-progress
**Last updated:** 2026-12-19

> One task per bounded unit of work. Each task maps to D4 architecture IDs,
> generated tickets where applicable, and EWP/evidence/execution artifacts.

## Phase A — Control-plane integration foundations

### [DP-T-001] Provider-neutral KeyVault broker sidecar with OpenBao backend

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-KEYVAULT`, `CNT-KEYVAULT.CMP-BROKER`, `CNT-KEYVAULT.CMP-OPENBAO`, `REL-KEYVAULT-KEYVAULT-01`, `REL-KEYVAULT-IDP-01`, `REL-CONTROL-PLANE-KEYVAULT-01` / `DEC-DP-030`
- **Depends on:** none
- **Acceptance:**
  - [x] Broker API `POST /v1/secrets/resolve` + public `/health`; OIDC userinfo auth, client/group allowlists, path-prefix scoping, no-store response, fail-closed errors, audit/metrics without secret values
  - [x] Swappable `SecretProvider` interface with OpenBao 2.7.4 KV v2 adapter (`src/alembic_platform/governance/keyvault_broker/provider.py`)
  - [x] Compose OpenBao internal-only + loopback broker service; defaults/placeholders safe; DEC-DP-030, spike page/nav, version matrix, D4 model updated before implementation
  - [x] Tests: `tests/governance/test_keyvault_broker.py` (broker auth/prefix/error + OpenBao adapter) green
- **Notes:** Production OpenBao hardening tracked as `DP-T-006`.

### [DP-T-002] Compose start/restart brings all platform containers online

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM` / `compose/docker-compose.yml`, `docs/start/getting-started.md`
- **Depends on:** DP-T-004 (D4-first docs)
- **Acceptance:**
  - [x] `COMPOSE_PROFILES=apps,compute,keyvault` in `.env.example` so plain `docker compose up/start/restart` include all app/compute/keyvault services
  - [x] Long-running services `restart: unless-stopped`; one-shot init services `on-failure` and exit 0; ingest job explicit `no`
  - [x] Consistent OpenBao dev token placeholder for openbao/keyvault-broker; fixed `supabase-storage` healthcheck IPv4 probe
  - [x] Verified `docker compose restart` and `stop`/`start`: all 49 long-running services running/healthy, 5 init containers exited 0; strict docs build clean
- **Notes:** One-shot init containers remain exited 0 by design; they re-run when started and seed state idempotently.

### [DP-T-005] Dex OIDC security-group claims and per-product service principals

- **Status:** done
- **Traceability:** `REL-CONTROL-PLANE-IDP-01`, `DEC-DP-029`, `docs/evidence/control-plane-integration.md` §1
- **Depends on:** DP-T-001
- **Acceptance:**
  - [x] Dex/OIDC emits `groups` security-group claims mapped to control-plane project profiles while preserving Portal/chaos RBAC (local static reference users/password + auth-code PKCE; existing platform clients unchanged)
  - [x] Per-product service principals (`product-orders-*`, `product-catalog-*`, `product-analytics-*`) with client-credentials tokens carrying `clientCredentialsClaims.groups` and distinct audiences; no shared-secret regressions
  - [x] `compose/verify/governance/verify-idp.sh` (9 passed), `tests/governance/test_control_plane_integration_config.py` and governance evidence updated; browser-style PKCE login through Dex to control-plane callback verified
- **Notes:** Local static users/placeholders are loopback-only; production workstation IdP federation remains a follow-up under DP-T-006/hardening. Unit/AC tests: `tests/governance/test_control_plane_integration_config.py`, `tests/core/test_authz.py`.

### [DP-T-006] OTLP collector control-plane ingestion, dashboards and OpenBao hardening

- **Status:** todo
- **Traceability:** `REL-API-DATAPLATFORM-01` (control-plane model), `DEC-DP-029`, `DEC-DP-030`
- **Depends on:** DP-T-001, DP-T-005
- **Acceptance:**
  - [ ] Collector accepts control-plane OTLP/HTTP logs/metrics/traces/audit with `d4.arch_id` and actor/principal attributes under existing redaction
  - [ ] Grafana dashboards/alerts cover auth denial, deployment/workflow, adapter and keyvault broker metrics
  - [ ] OpenBao production hardening: durable raft/file storage on bind mount, auto-unseal/AppRole/TLS, rotation/break-glass runbook, broker caching/rate limits, swap-adapter conformance test
- **Notes:** Local reference currently uses OpenBao dev mode; production hardening explicitly tracked.

### [DP-T-007] Unity Catalog/Iceberg product-principal grants and trust observations

- **Status:** in-progress
- **Traceability:** `REL-CONTROL-PLANE-UC-01`, `DEC-DP-029`, `docs/evidence/control-plane-integration.md` §3-4
- **Depends on:** DP-T-005
- **Acceptance:**
  - [x] Product deploy/runtime principals obtain UC/Iceberg grants through Dex token exchange (no shared `svc-platform` credentials for product deployments); `compose/init/governance/provision-uc-authz.sh` provisions identities/grants and live control-plane apply/rollback verified UC governance properties and runtime SELECT grants
  - [ ] Automated read-only catalog/lineage/freshness/quality/health observation feed exposes a stable contract for control-plane `POST /api/v1/trust/snapshots` (manual timestamped trust observation ingestion/card verified; automated platform feed remains)
  - [x] Verification evidence recorded in `docs/evidence/control-plane-integration.md` §8 and updated tests
- **Notes:** Base reference verifies product-principal UC integration; automated trust/lineage feed and finer per-schema UC scoping remain follow-ups. Unit/AC tests: `tests/governance/test_control_plane_integration_config.py`; live drill evidence in `EVD-DP-CPINT-01`.

### [DP-T-009] Local control-plane reference end-to-end lifecycle

- **Status:** done
- **Traceability:** `REL-CONTROL-PLANE-IDP-01`, `REL-CONTROL-PLANE-UC-01`, `REL-CONTROL-PLANE-KEYVAULT-01`, `DEC-DP-029`
- **Depends on:** DP-T-005, DP-T-007
- **Acceptance:**
  - [x] Local Dex exposes OIDC discovery/JWKS/password+auth-code grants for reference users with project-profile `groups`, a public `control-plane` PKCE client and per-product client-credentials service principals with group claims
  - [x] `compose/init/governance/provision-uc-authz.sh` provisions product deploy/runtime UC identities/grants through Dex token exchange without shared `svc-platform` credentials for product deployment; `compose/verify/governance/verify-idp.sh` verifies claims/product token exchange
  - [x] Live control-plane compose stack starts on the platform network; a new project/workspace/assets/service principals can be created, trust observation recorded, plan/apply approved through Flowable, UC tables/grants verified, rollback removes tables/empty namespace, and project metadata is deleted; stack tears down cleanly
  - [x] D4/planning/evidence/tests updated for both repositories
- **Notes:** Base local reference uses placeholder dev credentials committed only as env examples; production IdP/OpenBao hardening remains DP-T-006.

## Phase B — Documentation and governance (current tracking baseline)

### [DP-T-004] D4-first governance and planning/tracking baseline

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM` / `DEC-DP-030`
- **Acceptance:**
  - [x] D4 sidecar/docs updated before building KeyVault broker; D4-first rule added to AGENTS/standards
  - [x] Maintain plan/tasks/progress docs, EWP/evidence/execution artifacts, status and generated tickets for each increment
  - [x] Update nav/docs build and CI to validate platform EWP/evidence/execution artifacts
- **Notes:** Corrects the earlier gap where data-platform relied on `status.md`/spike pages without dedicated plan/tasks/progress tracking.

### [DP-T-008] Adopt upstream D4 v2.11.0 tooling, page template, Alembic naming and anatomy theme

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM` / `docs/reference/versions.md` / `EWP-DP-D4V211-01`
- **Depends on:** DP-T-004
- **Acceptance:**
  - [x] Vendor v2.11.0 tooling/schema/skill preserving tabbed diagram site behavior; copy the publishing CSS recipe; recompile pages and verify the docs build
  - [x] Rename display names to Alembic without touching traceability IDs or infrastructure identifiers
  - [x] Adopt `themes/anatomy.yaml` (v2.11 anatomy candidate with `node_width: 340`) and regenerate all artifacts, SVG exports and PlantUML/Structurizr renders
  - [x] Update plan/tasks/progress/status/evidence/versions docs and rerun all D4/test gates
- **Notes:** Supersedes the earlier v2.9.0 target. The control-plane repository adopted the same standard in `EWP-CONTROL-PLANE-06`.

### [DP-T-010] Portainer container management UI

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-PORTAINER`, `CNT-PORTAINER.CMP-CONSOLE`, `REL-ENG-PORTAINER-01` / `docs/evidence/portainer.md`
- **Depends on:** DP-T-004
- **Acceptance:**
  - [x] D4 sidecar models `CNT-PORTAINER`/`CMP-CONSOLE` and `REL-ENG-PORTAINER-01` with `plan_refs`; views recompiled before the compose change
  - [x] Compose `portainer` service (`portainer/portainer-ce:2.45.6`, `apps` profile) mounts the Docker socket and `data/portainer/`, publishes loopback HTTP `:9002` and HTTPS `:9443`
  - [x] Reference admin credential with a 12-character password (bcrypt hash in git-ignored `.env`; placeholder hash in `.env.example`), documented in the spike page and version matrix
  - [x] Verified compose config, Portainer API/UI reachability and admin API login with the 12-character reference password

### [DP-T-011] Local Git forge and CI testbed (Forgejo + Woodpecker)

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-SOURCECONTROL`, `CNT-CICD`, `REL-SOURCECONTROL-CICD-01` / `DEC-DP-031`, `docs/evidence/project-git-deployment.md`
- **Depends on:** DP-T-012 (deployment contract) for the demo pipeline
- **Acceptance:**
  - [x] Forgejo and Woodpecker server + Docker runner added loopback-only in a dedicated compose profile with durable state, PostgreSQL, Dex OIDC clients and OpenBao secret references; versions pinned in `docs/reference/versions.md`
  - [x] A separate demo project repository (never a core system repo) runs a pipeline on merge that calls the platform deployment client
  - [x] Runner security documented (root-equivalent Docker access, loopback only) and verification scripted

### [DP-T-012] Platform Deployment API (`CNT-DEPLOYMENT`)

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-DEPLOYMENT`, `CNT-DEPLOYMENT.CMP-API`, `CMP-ENVROUTER`, `CMP-ADAPTERS`, `REL-CICD-DEPLOYMENT-01`, `REL-CONTROL-PLANE-DEPLOYMENT-01`, `REL-DEPLOYMENT-UC-01`, `REL-DEPLOYMENT-KAFKA-01`, `REL-DEPLOYMENT-GRAFANA-01` / `DEC-DP-031`
- **Depends on:** DP-T-004
- **Acceptance:**
  - [x] OpenAPI contract for environment-scoped plan/apply/rollback with idempotency keys, plan-hash binding and source provenance (provider, repo, commit, pipeline run)
  - [x] Scoped OIDC/service-principal authentication and authorization per project + environment; cross-project/cross-environment access fails closed
  - [x] Environment router resolves `develop`/`uat`/`production` targets, adapter endpoints and credentials through the secret broker; manifests contain environment names only
  - [x] Planner, policy and Unity Catalog/Kafka/Grafana adapters shared/extracted from the existing deployer code (no second deployment engine)
  - [x] Tests: wrong environment denied, stale plan rejected, replay/idempotency, secret redaction, rollback restores prior state

### [DP-T-013] Control-plane Git client and UI promotion (handoff)

- **Status:** done
- **Traceability:** `EXT-CONTROL-PLANE`, `REL-CONTROL-PLANE-SOURCECONTROL-01`, `REL-CONTROL-PLANE-DEPLOYMENT-01` / `DEC-DP-031`
- **Depends on:** DP-T-012
- **Acceptance:**
  - [x] Project repository binding plus Forgejo/Gitea provider support; real branch, commit and pull-request creation with base-commit concurrency checks
  - [x] Proposal API/UI ("Save and propose change") with PR link, commit SHA, pipeline status and drift display
  - [x] `git-managed` and `ui-managed` project modes; UI promotion (diff, approval, promote develop → uat → production) for non-Git projects
  - [x] Control plane never executes project deployment; it records governance/approval state and calls the Deployment API only for UI-managed promotion
- **Notes:** Work lives in the `data-platform-control-plane` repo; this platform task tracks the boundary and contract.

### [DP-T-014] Dual-workflow end-to-end verification

- **Status:** done
- **Traceability:** `CNT-SOURCECONTROL`, `CNT-CICD`, `CNT-DEPLOYMENT` / `DEC-DP-031`
- **Depends on:** DP-T-011, DP-T-012, DP-T-013
- **Acceptance:**
  - [x] Workflow 1: UI design → commit/PR in project repo → pipeline → Deployment API → `develop`/`uat`/`production`
  - [x] Workflow 2: IDE edit → PR/merge → pipeline → Deployment API → environment
  - [x] Workflow 3: UI-managed project without Git promotes an immutable version between environments with approvals and rollback
  - [x] Reusable deployment CLI/pipeline template published for real project repos (GitHub Actions/GitLab CI/Woodpecker)

### [DP-T-015] Domain-aligned repository and documentation reorganization

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-DOCS`, `CNT-DOCS.CMP-SITE`, `CNT-DOCS.CMP-INDEX`, `EXT-CONTROL-PLANE` / `DEC-DP-033`
- **Depends on:** DP-T-004
- **Acceptance:**
  - [x] D4-first decisions/planning/EWP/execution artifacts updated before code; views/tickets/gates green
  - [x] `apps/` moved to `src/alembic_platform/<domain>/`, tests grouped by domain, configs/contracts/IaC/scripts/Compose/Docker paths updated with clean cutover
  - [x] Docs reorganized by domain, user/operator guides updated for Deployment API, Forgejo/Woodpecker, Git-managed and UI-managed flows, and source-path references refreshed
  - [x] Control-plane D4 architecture and selected docs published via checked-in synced snapshot with six-format tabs, provenance/drift check and docs MCP indexing
  - [x] Full tests, compose config, strict docs build, docs MCP and D4 gates/evidence updated
- **Notes:** Shared domain model: storage, streaming/ingestion, compute/query, catalog/governance, semantics/analytics, serving/applications, observability/operations, agents/AI, delivery/deployment, documentation/DX.

### [DP-T-016] Platform logo adoption and portal technology icon resolution

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-PORTAL`, `CNT-PORTAL.CMP-GALLERY`, `CNT-DOCS.CMP-SITE` / `DEC-DP-034`
- **Depends on:** DP-T-010, DP-T-015
- **Acceptance:**
  - [x] D4-first decision/sidecar/planning/EWP/execution updated and views/tickets gated before code
  - [x] Copy `alembic-logo.png` from control-plane docs into platform docs assets and portal/control-plane static assets; configure docs site logo/favicon, portal header/favicon, control-plane brand
  - [x] Fix/verify portal technology icon resolution: explicit mappings and vendored icons for every known container; Alembic logo only for branding/unknown fallback; recreate portal container on new src mount and verify distinct icons served
  - [x] Add focused tests/docs/evidence and rerun host tests, docs build/verify, portal image/API smoke and D4 gates
- **Notes:** Portal live page was still served by the pre-reorg container with an empty old `apps` mount, causing every gallery card to fall back to the generic platform glyph; new compose/code uses `src` and technology-specific icons.

### [DP-T-017] Adopt D4 v2.14.0 tooling, theme tokens and gates

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM`, `SYS-DATA-PLATFORM.CNT-DOCS` / `docs/reference/versions.md`
- **Depends on:** DP-T-015, DP-T-016
- **Acceptance:**
  - [x] Refresh vendored D4 tooling/schema/skills/harness wrappers to upstream v2.14.0 (preserving the domain script paths and root calculations)
  - [x] Refresh `themes/anatomy.yaml` from the v2.14 anatomy candidate (tinted classes, `auto_node_height`, `display_width: 688`, `node_width: 340`) and regenerate all D4 artifacts/tickets
  - [x] Update workflow/README/AGENTS/version references for the domain layout and v2.14.0; rerun D4 gates, docs build/verification, assurance/conformance and tests
- **Notes:** Latest upstream release is v2.14.0 (monospace/padding-aware anatomy width estimate); sidecar schema remains 1.0.

### [DP-T-018] Zava PostgreSQL-to-Bronze Dagster ingestion job

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`, `SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER` / `DEC-DP-035` / `EWP-DP-ZAVAINGEST-01`
- **Depends on:** DP-T-017
- **Acceptance:**
  - [x] Register `zava_bronze_ingestion` Dagster job and 02:00 UTC schedule in platform definitions
  - [x] Package psycopg + `zava_bronze.py` in ingest image; resolve `secret://` source password through KeyVault broker OIDC token exchange; write source tables to `platform.zava_bronze.<table>` with ingestion metadata
  - [x] Wire Dagster compose env/mounts (KeyVault broker, UC token exchange, lakehouse credentials, Zava source defaults) and UC grants for `zava_bronze`
  - [x] Tests, compose config, live job run and Zava Test 07 ingestion verification
  - [x] Update docs/evidence/planning/D4 gates
- **Notes:** Job code remains platform-owned/versioned; the control-plane UI authors pipeline assets referencing registered jobs. Vector/embedding tables are excluded from Bronze ingestion.

### [DP-T-019] Zava Silver/Gold transformation Dagster jobs and transformation trigger

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`, `SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER` / `DEC-DP-036` / `EWP-DP-ZAVATRANSFORM-01`
- **Depends on:** DP-T-018
- **Acceptance:**
  - [x] Register `zava_silver_transformation` and `zava_gold_transformation` Dagster jobs + schedules and package `zava_transformations.py`
  - [x] Silver conforms 8 Zava subjects with DQ results; Gold builds facts/dimensions/metrics/DQ results in `platform.zava_silver`/`platform.zava_gold`
  - [x] Add control-plane transformation-run API/UI trigger with durable history, audit and RBAC
  - [x] Wire UC grants, live run/table verification and Zava Test 09/11 verification; docs/evidence/D4 gates
- **Notes:** Transformation job code is platform-owned; control-plane UI exposes a Transformations dialog for Silver/Gold trigger/rationale/history.

### [DP-T-020] Zava Gold report semantic model and Grafana Cube SQL datasource

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-CUBE.CMP-MODEL`, `SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DATASOURCES` / `DEC-DP-037` / `EWP-DP-ZAVAREPORT-01`
- **Depends on:** DP-T-019
- **Acceptance:**
  - [x] Add Zava Gold Cube models `zava_sales` and `zava_inventory` with report-required measures/dimensions over Trino Gold tables
  - [x] Provision Grafana PostgreSQL datasource `cube-sql` to Cube SQL API and wire compose env credentials
  - [x] Add model/datasource tests, live Cube/Grafana and report validation verification, docs/evidence/D4 gates
- **Notes:** Control-plane `CP-T-152`/`DEC-CP-033` defines report dataset/metrics/dimensions/panels/filters and generates Cube SQL against this semantic model.

### [DP-T-021] Local Git provider credential seeding for KeyVault broker

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-KEYVAULT.CMP-BROKER`, `SYS-DATA-PLATFORM.CNT-DEPLOYMENT` / `DEC-DP-038` / `EWP-DP-ZAVAGITSECRET-01`
- **Depends on:** DP-T-020
- **Acceptance:**
  - [x] Add `scripts/delivery/seed_git_provider_secrets.py` and compose `git-provider-secret-init` to seed `control-plane/git/forgejo/token` from `GIT_FORGEJO_TOKEN` into OpenBao
  - [x] Document required reference path/token variable in compose env example and delivery guides; skip cleanly when unconfigured and fail closed without leaking values
  - [x] Unit/compose tests, live OpenBao seeding verification, docs/evidence/D4 gates
- **Notes:** Control-plane `CP-T-154` exposes/sends `credentialsRef` and resolves through broker; local control-plane-up also seeds from its `.env`.

### [DP-T-022] Local credentials docs page and Portal Git/CI overview UI

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-DOCS.CMP-SITE`, `SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW` / `DEC-DP-039` / `EWP-DP-PORTALGIT-01`
- **Depends on:** DP-T-021
- **Acceptance:**
  - [x] Add `docs/reference/local-credentials.md` with usernames/passwords/local reference logins for all stack systems and service/API credential names, linked from docs home/getting-started and nav
  - [x] Add Portal `/git` page and `/api/git` read-only summary of Forgejo repos and Woodpecker repos/pipelines, plus Forgejo/Woodpecker native links; tokens/secrets never exposed
  - [x] Persist generated Woodpecker API token locally for Portal, wire compose env/mount, add tests, docs/evidence and live verification
- **Notes:** Only committed local placeholders/reference logins documented; actual overrides stay in git-ignored `.env`.

### [DP-T-023] External Forgejo/Woodpecker OAuth sign-in and internal clone rewrite

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM.CNT-SOURCECONTROL.CMP-FORGE`, `SYS-DATA-PLATFORM.CNT-CICD.CMP-SERVER` / `DEC-DP-040` / `EWP-DP-GITOAUTH-01`
- **Depends on:** DP-T-022
- **Acceptance:**
  - [x] Set Forgejo `ROOT_URL`, Woodpecker OAuth host, Portal links and docs to external loopback URL `FORGEJO_PUBLIC_URL` (`forgejo.localhost:13030`) with compose network alias for server-side token exchange
  - [x] Keep Forgejo published loopback-only on `127.0.0.1:13030`; rewrite clone URLs in pipeline steps to internal `forgejo:13030` via `WOODPECKER_ENVIRONMENT` `GIT_CONFIG_*` while registering external and internal OAuth redirect URIs
  - [x] Update tests, verification docs/scripts and evidence; verify browser OAuth redirect, fresh repository activation and full Git/CI pipeline end to end
- **Notes:** Browser sign-in no longer redirects to `forgejo:3000`; fresh repositories retain internal clone reachability.

## Summary

| Metric | Count |
| :--- | :--- |
| Total tasks | 22 |
| Done | 20 |
| In progress | 1 |
| Todo | 1 |
| Blocked | 0 |

## Done definition

- [x] Task acceptance criteria checked with code/tests/docs
- [x] D4 sidecar/docs/annotations and generated views/tickets consistent
- [x] D4 doctor, contracts, agents, runtime/drift, assurance, conformance and linter checks green
- [x] Plan/tasks/progress/EVP/evidence/execution artifacts updated/committed with each increment
