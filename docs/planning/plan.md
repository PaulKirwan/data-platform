# Plan: Data Platform Operations, Integration and Governance Delivery

**Related:** [Tasks](tasks.md) · [Progress log](progress.md) · [Status](status.md) · [Generated tickets](tickets.md) · [Decisions](../decisions.md) · [Architecture](../architecture/index.md) · [`system.arch.yaml`](../../system.arch.yaml)

**Plan ID:** PLAN-DP-01
**Status:** in-progress (Phase F delivered)
**Author:** data-platform-team
**Date:** 2026-12-19
**Traceability:** `SYS-DATA-PLATFORM` / `CNT-*` / `REL-*`

## 1. Objective

Keep Alembic operable, secure, observable and
integrated with the external control plane by maintaining explicit plans,
tracked tasks, progress logs, EWP/evidence/execution artifacts and generated
tickets for every increment — not only build-time spike notes.

## 2. Operating principles

- **D4-first:** before building, deploying or verifying a behavioral or
  architecture change, update `system.arch.yaml`, hand-written docs/decisions,
  contracts and planning artifacts, then recompile views/tickets.
- **Track every increment:** update `plan.md`, `tasks.md`, `progress.md`,
  EWP/evidence/execution artifacts and `status.md`; never rely on ad-hoc chat or
  commit messages as the tracking record.
- **Governance gates:** `d4_doctor`, compile/determinism, tickets freshness,
  policy, contracts, agent profiles/runtime, EWP/evidence/execution, assurance,
  conformance and strict linter must pass; docs nav/build and host tests must
  stay green.
- **Security and fail-closed defaults:** no secrets in git/docs/manifests/logs;
  keyvault access only through the provider-neutral broker; OIDC/RBAC and
  audit/telemetry on mutations; compose restart/start must restore all
  long-running platform services.

## 3. Workstreams and phases

### Phase A — Control-plane integration foundations (local reference delivered)

- **KeyVault broker capability:** provider-neutral broker sidecar (`CNT-KEYVAULT`)
  exposing `POST /v1/secrets/resolve`, OpenBao 2.7.4 first backend behind a
  swappable provider adapter, OIDC caller auth, allowlists and path-prefix
  scoping, OpenBao internal-only, no secret values in telemetry/audit.
- **Remaining integration requirements (`DEC-DP-029`):** Dex OIDC
  security-group claims and per-product service principals; collector
  ingestion/dashboards/alerts for control-plane OTLP/audit; Unity Catalog/
  Iceberg product-principal grants and read-only trust/lineage observations.
  Interface details are in
  [`docs/evidence/control-plane-integration.md`](../evidence/control-plane-integration.md).
  **Delivered (`DP-T-005`, `DP-T-009`):** local reference Dex static users with
  OIDC `groups` claims, public `control-plane` PKCE client, per-product
  service-principal clients with client-credentials group claims, UC product
  principal identity/privilege provisioning, and a live control-plane
  create -> plan -> approve -> apply -> verify -> rollback -> teardown drill
  against the platform stack. `DP-T-007` product-principal UC grants are
  verified; automated trust/lineage observation feed and finer per-schema
  scoping remain; OTLP collector dashboards/hardening remain `DP-T-006`.
- **Verification:** `tests/governance/test_keyvault_broker.py`; broker auth/prefix/error
  tests; `tests/governance/test_control_plane_integration_config.py`; `compose/verify/governance/verify-idp.sh`
  (9/9), `compose/init/governance/provision-uc-authz.sh` (18/0) and live control-plane e2e drill
  (`EVD-DP-CPINT-01`).

### Phase B — Compose operability and restart reliability (done)

- Ensure `docker compose up -d`, `docker compose start` and `docker compose
  restart` bring all long-running platform services online:
  `COMPOSE_PROFILES=apps,compute,keyvault` in `.env.example`, restart policies,
  consistent OpenBao token fallback, fixed `supabase-storage` IPv4 healthcheck.
- **Portainer management UI (`DP-T-010`, done):** loopback-only Portainer CE
  2.45.6 (`CNT-PORTAINER`, `apps` profile) with Docker socket access and
  `data/portainer/` state; the reference admin credential uses a 12-character
  password from the git-ignored `.env`. D4 (`REL-ENG-PORTAINER-01`) and the
  spike page were written before the compose service.
- **Verification:** compose config validation; `docker compose restart` and
  `stop`/`start` leave 49 long-running services running/healthy and 5 one-shot
  init containers exited 0; Portainer UI/API reachable on loopback with the
  12-character admin login; `scripts/docs/build-docs.sh` strict build clean.

### Phase C — D4 v2.11.0 adoption, Alembic naming and anatomy theme (delivered 2026-12-19)

- Vendored upstream D4 v2.11.0 tooling, schema and skill; adopted the v2.11 page
  template (name-first titles with view names, `d4-table` hooks, flat
  relationships, node-note cards, legend) with the `d4-docs.css` recipe in the
  site stylesheet; kept the tabbed diagram pages.
- Renamed product display names to Alembic (sidecar names, docs, site title,
  compose display names, MCP/API/UI titles). Traceability IDs, repository names
  and infrastructure identifiers are unchanged.
- Adopted the v2.11 anatomy candidate as the project theme
  (`themes/anatomy.yaml`, `node_width: 340`) and regenerated all 106 targets,
  the Draw.io SVG exports and the PlantUML/Structurizr renders.
- **Verification:** compile/determinism/tickets, docs nav/build, linter
  (0 errors), policy/contracts/EWP/evidence/execution, assurance/conformance
  and host tests green after the upgrade.

### Phase D — Operational hardening and release readiness (pending)

- OpenBao production hardening (raft/file storage on bind mount,
  auto-unseal/AppRole/TLS, rotation/break-glass runbook, broker caching/rate
  limits); backup/restore and chaos drills for new durable state; provider
  adapter swap conformance test.
- **Verification:** hardened compose/test profile, chaos/backup evidence,
  updated runbooks and DEC-DP-030 follow-ups closed.

### Phase E — External project repositories, Git/CI testbed and platform Deployment API (delivered)

Boundary (`DEC-DP-031`, [`docs/evidence/project-git-deployment.md`](../evidence/project-git-deployment.md)):
data-platform projects live in their own repositories with their own deployment
systems; they are never added to the core `data-platform` or
`data-platform-control-plane` repos. The control plane designs/governs, commits
proposals to project repos and drives UI promotion for non-Git projects; the
platform provides the environment-aware deployment target.

- **`DP-T-011` Local Git forge and CI testbed:** add Forgejo (Git hosting) and
  Woodpecker CI (server + Docker runner) loopback-only in a dedicated compose
  profile, with PostgreSQL, Dex OIDC and OpenBao secret references; create a
  separate demo project repository with a pipeline that calls the Deployment
  API. No bespoke Git/CI product.
- **`DP-T-012` Platform Deployment API (shared engine in the platform per
  `DEC-DP-032`):** promote `CNT-DEPLOYMENT` from the design to a service:
  environment router (`develop`/`uat`/`production`), scoped OIDC/service-principal
  auth, idempotent plan/apply/rollback, plan-hash binding, provenance
  (repo/commit/pipeline run), audit/telemetry, and platform-hosted planner,
  policy and Unity Catalog/Iceberg, Kafka/Apicurio, Grafana and remaining
  adapters. Git pipelines submit project contract/config; UI-managed projects
  promote immutable platform-held versions through the same API.
- **`DP-T-013` Control-plane Git client and promotion UI (handoff to the
  control-plane repo):** project-to-repository binding, Forgejo/Gitea provider
  support, real branch/commit/PR proposal flow, `git-managed` vs `ui-managed`
  modes, UI promotion between environments, PR/pipeline status. The control
  plane does not execute project deployment.
- **`DP-T-014` Dual-workflow verification:** UI design → commit/PR → project
  pipeline → Deployment API; IDE edit → PR/merge → pipeline → Deployment API;
  UI-managed promotion develop → uat → production; plus a reusable deployment
  CLI and pipeline template for real project repos.
- **Verification:** compose and pipeline drill evidence, Deployment API
  authorization/idempotency/rollback tests, environment-routing tests, and
  docs/D4 updates for each increment.

### Phase F — Domain-aligned repositories and documentation publication (delivered)

- Reorganize `data-platform` code/tests/configs/IaC/scripts into the ten shared
  platform domains under `src/alembic_platform/` with a clean cutover from `apps/`.
- Reorganize docs into domain folders, update user/operator guides for Deployment
  API, Forgejo/Woodpecker, Git-managed and UI-managed workflows, and publish the
  control-plane D4 architecture snapshot with tabbed diagrams and MCP indexing.
- Execute `DP-T-015` under `EWP-DP-REORG-01` / `DEC-DP-033`; verify all tests, docs
  build, D4 gates and cross-repo publication checks.

### Phase G — Platform logo and portal technology icons (delivered)

- Adopt `alembic-logo.png` from the control-plane docs directory as the
  canonical platform logo (docs header/favicon, portal header/favicon, control
  plane brand) and fix portal gallery icon resolution so every known container
  shows its technology-specific icon rather than a shared generic glyph.
- Execute `DP-T-016` under `EWP-DP-BRAND-01` / `DEC-DP-034`; validate with
  focused tests, docs build/verify and portal API/HTML/assets smoke checks.

### Phase H — D4 v2.14.0 tooling adoption (delivered)

- Refresh vendored tooling/schema/skills/harness wrappers to D4 v2.14.0,
  adopt the v2.12+ anatomy candidate tokens (`auto_node_height`,
  `display_width`, monochrome tints) and v2.13/v2.14 label metrics; regenerate
  views/tickets/SVG renders and keep CI/docs/test gates green under domain
  script paths.

## 4. Rollout and verification gates

- [x] Planning/tasks/progress/EWP/evidence/execution and tickets/docs links
  remain maintained for the KeyVault and compose increments.
- [x] Compose start/restart reliability verified across all profiles.
- [x] Portainer management UI added to the stack (D4-first) and verified on loopback.
- [x] Host tests, docs build, D4 doctor/linter/drift/assure/conformance green.
- [x] Phase A local reference OIDC groups/PKCE/product principals, UC product-principal grants and base control-plane lifecycle verified end to end (`DP-T-005`, `DP-T-009`).
- [ ] Phase A remaining OTLP collector dashboards/OpenBao hardening (`DP-T-006`) and automated trust/lineage observation feed (`DP-T-007`).
- [x] Phase C D4 v2.11.0 adoption complete.
- [ ] Phase D hardening and release checklist complete.
- [x] Phase E delivered (`EWP-DP-PHASEE-01`, `DEC-DP-032`, `DP-T-011` to `DP-T-014`): platform Deployment API/shared engine, Forgejo/Woodpecker Git/CI testbed, control-plane Git proposal/promotion flows and dual-workflow live drill.
- [x] Phase F domain-aligned repository/docs reorganization and control-plane architecture publication delivered (`DP-T-015`, `EWP-DP-REORG-01`, `DEC-DP-033`): code under `src/alembic_platform/<domain>/`, docs by domain, user/operator delivery guides, published control-plane D4 snapshot with six-format tabs and MCP indexing; docs verify 32/32, host tests 59 passed/133 skipped, D4 gates green.
- [x] Phase G platform logo adoption and portal technology icon fix delivered (`DP-T-016`, `EWP-DP-BRAND-01`, `DEC-DP-034`): canonical `alembic-logo.png` in docs/portal/control-plane branding; portal gallery shows distinct technology-specific icons; host tests 64 passed/133 skipped, docs verify 34/34, D4 gates green.
- [x] Phase H D4 v2.14.0 tooling adoption delivered (`DP-T-017`, `EWP-DP-D4V214-01`): vendored tools/schema/skills/theme refreshed, domain script paths preserved, views/SVGs regenerated, D4 gates and docs/test verification green.

## 5. Risks

| Risk | Mitigation |
| :--- | :--- |
| Planning artifacts drift from implementation | Require plan/tasks/progress/EWP/evidence/ticket updates in every increment and CI validation. |
| Compose profiles or failed services leave the stack partially offline | `COMPOSE_PROFILES` default, restart policies, healthchecks and start/restart verification. |
| KeyVault provider coupling or secret leakage | Broker provider interface, OIDC/prefix scoping, redaction, no value logging, swap adapter tests. |
| OIDC/OTLP/UC integration gaps block control-plane deployments | Tracked in `DEC-DP-029` and `docs/evidence/control-plane-integration.md`; implement additively behind contracts. |
| Project repositories or deployment pipelines get coupled into the core system repos/control plane | `DEC-DP-031` boundary: external project repos, platform-owned Deployment API, control plane as Git client/promotion UI only. |
| Local CI runner is root-equivalent on the host | Loopback-only dedicated profile, documented warning; rootless/isolated runner is a hardening follow-up. |

### Phase I — Zava PostgreSQL-to-Bronze ingestion job (delivered)

- Implement `DP-T-018` / `DEC-DP-035` / `EWP-DP-ZAVAINGEST-01`: register the
  platform-owned `zava_bronze_ingestion` Dagster job, package the Postgres ->
  Bronze Iceberg script, wire KeyVault/UC/lakehouse platform settings, add UC
  privileges for `zava_bronze`, and verify control-plane-triggered ingestion.

### Phase J — Silver/Gold transformation jobs and transformation trigger (delivered)

- Implement `DP-T-019` / `DEC-DP-036` / `EWP-DP-ZAVATRANSFORM-01`: platform
  Silver and Gold transformation jobs/schedules, DQ results, metric models,
  control-plane transformation trigger/history UI, UC grants and live tests.


### Phase K — Zava Gold reporting semantic model and Grafana datasource (delivered)

- Implement `DP-T-020` / `DEC-DP-037` / `EWP-DP-ZAVAREPORT-01`: register Zava
  Gold Cube models (`zava_sales`, `zava_inventory`) over Trino Gold tables and
  provision the Grafana `cube-sql` PostgreSQL datasource with compose credential
  wiring so control-plane report dashboards/questions execute real Gold queries.


### Phase L — Local Git provider credential seeding for control-plane proposals (delivered)

- Implement `DP-T-021` / `DEC-DP-038` / `EWP-DP-ZAVAGITSECRET-01`: seed
  `control-plane/git/forgejo/token` into OpenBao from local `GIT_FORGEJO_TOKEN`
  via a platform one-shot bootstrap and compose wiring, document the reference
  path and verify Zava Git-integrated proposal flow without manual seeding.


### Phase M — Local credentials page and Portal Git/CI overview (delivered)

- Implement `DP-T-022` / `DEC-DP-039` / `EWP-DP-PORTALGIT-01`: document local
  reference usernames/passwords for every system on the docs site (without
  committing runtime secrets) and add a read-only Platform Portal Git & CI view
  listing Forgejo repositories and Woodpecker pipelines with links to the
  native UIs.


### Phase N — External Forgejo/Woodpecker OAuth sign-in (delivered)

- Implement `DP-T-023` / `DEC-DP-040` / `EWP-DP-GITOAUTH-01`: use the external
  loopback URL for Forgejo/Woodpecker OAuth sign-in and Portal/native links,
  keep Forgejo loopback-only on `127.0.0.1:13030`, and rewrite pipeline clone
  URLs to the internal compose service so fresh repo activations still clone
  and deploy successfully.
