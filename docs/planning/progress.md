# Progress Log: PLAN-DP-01

**Related:** [Plan](plan.md) · [Tasks](tasks.md) · [Status](status.md) · [Architecture](../architecture/index.md) · [Decisions](../decisions.md)

**Subject:** PLAN-DP-01
**Rule:** Add a dated entry at the top for every work session. Never delete
entries; corrections are new entries referencing the old one.

---

## 2026-12-20 — Silver/Gold transformation jobs and control-plane trigger (delivered, DP-T-019)

**Status after session:** delivered — Silver/Gold transformations materialize in Unity Catalog and are triggerable from the control-plane UI

### Completed

- [x] Added `DEC-DP-036`, `DP-T-019`, `EWP-DP-ZAVATRANSFORM-01` and `RUN-DP-ZAVATRANSFORM-01`.
- [x] Added `zava_transformations.py` packaged into the ingest image; Silver cleanses/conforms 8 subjects with DQ records and Gold builds facts/dimensions/metrics/DQ in `platform.zava_silver`/`platform.zava_gold`.
- [x] Registered `zava_silver_transformation`/`zava_gold_transformation` Dagster jobs and schedules; added UC grants on Silver/Gold schemas.
- [x] Added control-plane transformation-run API/table/UI dialog with Silver/Gold triggers, rationale, history, RBAC and audit.
- [x] Live ran transformations, verified tables/metrics/DQ; Zava Test 09/11 verified.

### In Progress

- None.

### Blocked / Decisions Needed

- None.

### Next Session

1. Continue Zava acceptance Tests 12/14.

### Evidence Added

- `EVD-DP-ZAVATRANSFORM-01`: transformation unit tests, live Dagster runs, Silver/Gold table/metrics/DQ verification and control-plane trigger tests.

## 2026-12-20 — Zava PostgreSQL-to-Bronze Dagster ingestion job (delivered, DP-T-018)

**Status after session:** delivered — platform-owned `zava_bronze_ingestion` job registered, packaged and verified through control-plane trigger

### Completed

- [x] Added `DEC-DP-035`, `DP-T-018`, `EWP-DP-ZAVAINGEST-01`, `RUN-DP-ZAVAINGEST-01` and stale-token-safe UC exchange in Dagster.
- [x] Added `src/alembic_platform/streaming/ingest/zava_bronze.py` with source discovery (excluding vector/embedding tables), ingestion metadata columns and PyIceberg overwrite to `platform.zava_bronze.<table>`.
- [x] Added psycopg to ingest image, registered `zava_bronze_ingestion` job + schedule in Dagster definitions, wired compose KeyVault/UC/lakehouse/source env and mounts, and granted `svc-platform` access on `zava_bronze`.
- [x] Rebuilt ingest/dagster images, ran the job live and verified Bronze tables in Unity Catalog and Zava Test 07 trigger.
- [x] Updated docs/evidence/planning and D4 gates.

### In Progress

- None.

### Blocked / Decisions Needed

- None.

### Next Session

1. Continue Zava acceptance Tests 09–14 against control-plane v1.2.5 + platform ingestion job.

### Evidence Added

- `EVD-DP-ZAVAINGEST-01`: job registration, host tests, compose config, live ingestion rows/tables and control-plane trigger evidence.

## 2026-12-20 — D4 v2.14.0 tooling adoption (delivered)

**Status after session:** delivered — both repositories now vendor D4 v2.14.0

### Completed

- [x] Refreshed data-platform vendored tooling/schema/skills/harness wrappers from upstream D4 v2.14.0 (tools, schema, `d4_linter.py`, skill/harness copies, and domain-mapped `scripts/d4/*` / `scripts/docs/*` scripts with preserved root calculations).
- [x] Updated `themes/anatomy.yaml` to the v2.14 anatomy candidate (tinted class cards, `auto_node_height: true` / `max_node_height: 136`, `display_width: 688`, `node_width: 340`) and regenerated all declared views, SVGs and tickets.
- [x] Updated `.github/workflows/d4.yml`, `README.md`, `AGENTS.md`, `docs/reference/versions.md` for v2.14.0 and the domain-layout roots (`--src src` only).
- [x] Verification: D4 doctor/compile/determinism/tickets/contracts/policy/EWP/evidence/execution/linter, assurance/conformance, docs nav/build/MCP and host tests pass; evidence hashes refreshed.

### In Progress

- None.

### Blocked / Decisions Needed

- None.

### Next Session

1. Track future D4 releases using the upstream manifest/`d4_init.py --update` mapping; keep the anatomy candidate tokens aligned with upstream.

### Evidence Added

- `EVD-DP-D4V214-01`: tooling/theme refresh, regenerated artifacts, tests, docs and D4 gates on v2.14.0.
- `EVD-DP-D4V214-02`: assurance/conformance and CI-gate verification.

## 2026-12-20 — Platform logo and portal technology icons (delivered)

**Status after session:** delivered — platform logo adopted across docs/portal/control-plane and portal technology icons fixed and live-verified

### Completed

- [x] Recorded `DEC-DP-034` and `DP-T-016` with `EWP-DP-BRAND-01` / `RUN-DP-BRAND-01`; updated portal/docs sidecar descriptions and compiled/gated before code changes.

### Completed

- [x] Copied/committed `alembic-logo.png` from the control-plane docs directory into `docs/assets/alembic-logo.png`, portal `static/alembic-logo.png`, and control-plane UI public assets; configured Zensical `logo`/`favicon`, portal header/favicon/platform fallback and control-plane top-bar brand/favicon.
- [x] Fixed portal technology icon resolution: explicit per-container mappings and vendored icons for Trino, Forgejo, Portainer, KeyVault, Woodpecker CI and Platform Deployment (plus existing marks); Alembic logo is used only for branding and unknown-technology fallback. Added focused TDD tests for docs branding and portal gallery icon/asset resolution.
- [x] Fixed compose portal/alert-bridge `PYTHONPATH=/app/src` for the domain-layout src mount and recreated the live portal container; live `/api/gallery` returned 33 tiles with 30 distinct technology icon URLs, all `/static/icons/*.svg`, and landing HTML includes the Alembic logo header/favicon.
- [x] Updated portal verification (`verify-apps.sh`), docs verification (`verify-docs.sh` checks logo asset/header), README/icon docs, evidence and control-plane brand decision `DEC-CP-028`.
- [x] Verification: host tests 64 passed/133 skipped; docs build clean (`svg_blocks=30 format_tabs=6`); live docs/MCP verification 34 passed/0 failed; D4 gates green.

### In Progress

- None.

### Blocked / Decisions Needed

- None.

### Next Session

1. Use the Alembic logo consistently in future docs/portal/control-plane surfaces; keep portal gallery mappings explicit for new containers.

### Evidence Added

- `EVD-DP-BRAND-01`: focused branding/portal icon tests, host suite, docs build and live docs/portal verification.
- `EVD-DP-BRAND-02`: D4 gates/evidence refresh for branding change.

## 2026-12-20 — Domain-aligned repository and documentation reorganization (delivered)

**Status after session:** delivered — code, tests, configs, scripts, docs, user guides and published control-plane architecture reorganized by domain

### Completed

- [x] Recorded `DEC-DP-033` and `DP-T-015` with `EWP-DP-REORG-01` / `RUN-DP-REORG-01`; updated the D4 documentation node description and compiled/validated before moving files.

### Completed

- [x] Moved `apps/**` into `src/alembic_platform/<domain>/` (core, storage/streaming, compute, catalog/governance, semantics, analytics, serving, observability, agents, deployment, operations, docs), grouped tests under `tests/<domain>/`, and relocated configs/contracts/IaC/scripts/Compose verification and init scripts by domain/function.
- [x] Clean cutover: updated Python imports/entrypoints, Dockerfiles/build contexts, Compose paths/PYTHONPATH/mounts, deployment CLI/templates, D4 roots/contract globs/EWP artifact globs, pipeline scripts, Make/test paths and docs links; removed legacy top-level `apps/` directory and outdated empty directories.
- [x] Reorganized docs into `start/`, `domains/<domain>/`, shared `connecting/`, `reference/`, `evidence/`, stable generated `architecture/`; updated landing pages, Zensical nav, docs MCP scope/sidecar loading and D4/evidence paths.
- [x] Added/updated user and operator guides for the Platform Deployment API, Forgejo/Woodpecker Git/CI testbed, Git-managed projects, UI-managed promotion/rollback, Platform Portal vs Alembic Control Plane distinction, telemetry and platform overview.
- [x] Added `scripts/docs/sync-control-plane-docs.py` with provenance manifest and `--check`; published control-plane architecture (Draw.io/PlantUML/Structurizr/Mermaid/source tabs, overview, decisions, threat model, runbooks, standards) under `docs/domains/delivery/control-plane/`; extended site preparation and docs MCP to index both sidecars.
- [x] Verification: host tests `59 passed, 133 skipped`; `compose/verify/docs/verify-docs.sh` `32 passed, 0 failed` (site + MCP smoke); docs build `svg_blocks=30 format_tabs=6`; sync `--check` OK; compose config valid; D4 doctor/compile/determinism/tickets/contracts/EWP/evidence/execution/linter green.

### In Progress

- None.

### Blocked / Decisions Needed

- None.

### Next Session

1. Operate the domain-organized repositories/site and control-plane snapshot publication; refresh snapshot after control-plane docs changes.

### Evidence Added

- `EVD-DP-REORG-01`: host tests, docs sync/prepare tests, docs site build and docs/MCP live verification.
- `EVD-DP-REORG-02`: D4 compile/determinism/contracts/EWP/evidence/execution/linter and docs navigation/sync gates.

## 2026-12-20 — Phase E Git integration and platform Deployment API (delivered)

**Status after session:** delivered — `CNT-DEPLOYMENT`, Forgejo/Woodpecker testbed and control-plane Git/promotion flows verified live

### Completed

- [x] D4-first: contracts (`deployment-api.openapi.yaml`, `deployment-environment.schema.json`), `config/deployment/deployment.yaml`, active sidecar entities/relationships, `DEC-DP-032`, `EWP-DP-PHASEE-01` / `RUN-DP-PHASEE-01` updated and compiled before implementation.
- [x] `DP-T-012` Platform Deployment API/shared engine: extracted planner, policy and adapters into `src/alembic_platform/deployment/engine`; added environment router with catalog/schema/topic prefixes and `secret://platform/deployment/<env>/credentials` resolution via KeyVault broker; scoped OIDC authorization (`config/deployment/deployment.yaml` + `deployment_scopes` claims); immutable project versions; idempotent plan/apply/rollback with plan-hash binding and reversible rollback selection; source provenance, audit and metrics. Deployment API service (`127.0.0.1:8206`), PostgreSQL store and broker-seeded credentials added to compose; KeyVault broker now allows `platform/` prefix.
- [x] `DP-T-011` Local Git/CI testbed: Forgejo 12.0.0 + PostgreSQL, Woodpecker server/agent v3.21.0 loopback-only `gitci` profile, Dex OIDC clients and OpenBao credential references, OAuth/Woodpecker automated setup, and separate `gitci-admin/demo-project` repository with `.woodpecker.yaml`; reusable `python -m alembic_platform.deployment.cli` and `templates/project/woodpecker.yaml`.
- [x] `DP-T-013` Control-plane handoff in `data-platform-control-plane`: delivery modes/repository binding, Forgejo/Gitea branch/commit/PR proposals with base-commit concurrency, PR/commit/pipeline/drift API and Git view, immutable versions and SoD promotion/rollback through the platform Deployment API only. See control-plane `EWP-CONTROL-PLANE-22` / `EVD-CONTROL-PLANE-37..39`.
- [x] `DP-T-014` Live dual-workflow verification: `scripts/delivery/gitci_e2e.py` deploys `demo-project` on merge into develop; control-plane `scripts/control-plane-git-e2e.py` verified workflow 1 (UI proposal -> Forgejo PR/merge -> Woodpecker pipeline -> Deployment API -> `dev_git_e2e_ui.orders`), workflow 2 (IDE PR/merge -> pipeline -> `orders_v2`), and workflow 3 (UI-managed v1 promoted develop->uat->production with approval and production rollback), with cleanup and no leaked secrets.
- [x] Verification: data-platform host tests `58 passed, 133 skipped` (compose config valid); control-plane `207 passed`/`135 UI tests`; D4 doctor/compile/determinism/tickets/contracts/EWP/evidence/execution/linter and strict docs build green.

### In Progress

- None.

### Blocked / Decisions Needed

- None. Rootless/isolated Woodpecker runner, dynamic Git provider webhooks for Forgejo/Gitea, and production credential/secret-manager hardening remain infrastructure follow-ups.

### Next Session

1. Operate Phase E via `docs/evidence/project-git-deployment.md`, versions matrix and runbooks; no open Phase E tasks.

### Evidence Added

- `EVD-DP-PHASEE-01`: Deployment API/shared engine/environment router/scope/store/CLI/config tests.
- `EVD-DP-PHASEE-02`: live Forgejo/Woodpecker pipeline -> Deployment API drill and control-plane dual-workflow verification.
- `EVD-DP-PHASEE-03`: D4/contracts/EWP/evidence/execution, strict docs build and compose checks.

## 2026-12-20 — Project repositories, Git/CI testbed and platform Deployment API (design)

**Status after session:** on-track (documentation only; no code implemented)

### Completed

- [x] Recorded the revised boundary in `DEC-DP-031`: data-platform projects
  keep their own repositories and deployment systems; the control plane is a
  Git client and governance/promotion UI; the platform owns an
  environment-aware Deployment API.
- [x] Added the D4 design model (`CNT-SOURCECONTROL`, `CNT-CICD`,
  `CNT-DEPLOYMENT` with components and planned relationships) and the
  `L3-deployment` view in all five formats; recompiled every declared view.
- [x] Wrote `docs/evidence/project-git-deployment.md` with the tooling
  evaluation (Forgejo + Woodpecker recommended; alternatives compared), the
  two project modes (`git-managed` / `ui-managed`), the Deployment API shape
  and the environment model.
- [x] Updated the plan and task breakdown with `DP-T-011` (local Git/CI
  testbed), `DP-T-012` (Deployment API), `DP-T-013` (control-plane Git
  client/promotion, handoff) and `DP-T-014` (dual-workflow verification), plus
  the EWP/execution tracking package.
- [x] Docs/MCP nav updated for the new architecture and evidence pages; strict
  docs build and D4 linter green (0 errors).

### In Progress

- None (implementation explicitly handed off).

### Blocked / Decisions Needed

- None; open design questions are listed in the spike page (PR-only commits,
  merged-commit deployment, version retention, service placement).

### Next Session

1. Start `DP-T-012` (Deployment API contract) and `DP-T-011` (Forgejo +
   Woodpecker testbed), then hand `DP-T-013` to the control-plane repo.
2. Verify the three workflows in `DP-T-014`.

### Evidence Added

- `EVD-DP-PROJECTGIT-01`: documentation-only design update; D4 compile/lint and
  strict docs build.

## 2026-12-19 (latest) — D4 v2.11.0 adoption, Alembic naming and anatomy theme

**Status after session:** on-track

### Completed

- [x] `DP-T-008` (D4-first) — Vendored the D4 v2.11.0 compiler, linter, schema and skill (`tools/`, `d4_linter.py`, `schema/`, `skills/d4/SKILL.md`); the project `scripts/d4/compile-all.py` keeps its relative-depth check mode.
- [x] Renamed product display names to Alembic: sidecar `system.name` and the control-plane external, README, docs, site title/description/copyright, compose display names (Metabase, Supabase SMTP/organization/project), docs MCP title and instruction text, web-app title/eyebrow/footer and the layered-stack SVG. Traceability IDs, repository names and infrastructure identifiers are unchanged; `compose/verify/docs/verify-docs.sh` and `compose/init/analytics/setup-metabase.sh` were updated to the new name.
- [x] Adopted the v2.11 anatomy candidate as the project theme (`themes/anatomy.yaml`: white class cards on a tinted canvas, reader-first left-aligned anatomy, chip edge labels, muted slate connectors) with `node_width: 340`; `d4.config.yaml` points at it. A `node_height: 120` trial cleared the new `D4-L058` vertical-fit warnings but pushed `L2-data` past the hard viewport, so the default height is kept and the seven warnings are accepted.
- [x] Adopted the v2.11 page template with the `d4-docs.css` recipe (`docs/stylesheets/d4-docs.css`, added to `extra_css`); corrected the Structurizr tab caption, which still claimed the render does not use the D4 theme.
- [x] Regenerated all 106 targets and tickets, re-exported the 21 Draw.io SVGs and re-rendered the PlantUML and Structurizr SVGs; docs site build clean (`svg_blocks=22 format_tabs=6`).

### In Progress

- None.

### Blocked / Decisions Needed

- None.

### Next Session

1. Rebuild and restart the `docs` / `docs-mcp` containers so the running site and MCP serve the renamed, regenerated documentation, then run `compose/verify/docs/verify-docs.sh`.
2. Reader-profile sizing for the published docs (v2.10 made it lint-clean; 17 of 21 views stay below 9 px at 688 px, so it needs a decision).
3. Phase D operational hardening and release readiness.

### Evidence Added

- `EVD-DP-D4V211-01`: D4 v2.11.0 upgrade, rename, anatomy theme and page-template verification (compile freshness, determinism, tickets, docs nav/build, linter, policy/contracts/EWP/evidence/execution, assurance/conformance, host tests).

## 2026-12-19 (later) — Portainer container management UI

**Status after session:** on-track

### Completed

- [x] `DP-T-010` (D4-first) — Added `CNT-PORTAINER` / `CMP-CONSOLE` and
  `REL-ENG-PORTAINER-01` to the sidecar with `plan_refs`, recompiled every
  declared view/ticket, then added the `portainer` compose service
  (`portainer/portainer-ce:2.45.6`, `apps` profile) with the Docker socket,
  `data/portainer/` durable state and loopback HTTP `:9002` / HTTPS `:9443`.
- [x] Reference admin credential with a 12-character password: bcrypt hash
  supplied through the git-ignored `.env`
  (`PORTAINER_ADMIN_PASSWORD_HASH`), placeholder hash in `.env.example`,
  documented in `docs/evidence/portainer.md` and the version matrix.
- [x] Verified compose config, HTTP `200` on `/api/system/status`, HTTPS UI
  `200`, `POST /api/auth` returns a JWT for admin with the 12-character
  reference password, and the console sees the local Docker environment
  (83 containers through the mounted socket).
- [x] D4 doctor/linter green (0 errors, 67 warnings), strict docs build clean,
  nav updated for the new spike page.

### In Progress

- None.

### Blocked / Decisions Needed

- None.

### Next Session

1. Continue the existing control-plane integration tasks (`DP-T-005`,
   `DP-T-007`, `DP-T-009`) and D4 v2.9.0 adoption (`DP-T-008`).

### Evidence Added

- `EVD-DP-PORTAINER-01`: Portainer compose/API/UI and admin login checks plus
  the D4/docs gates.

**Correction:** this entry supersedes the duplicate Portainer entry below; the
reference admin password was rotated to 12 characters (see the Credentials
section of `docs/evidence/portainer.md`).

## 2026-12-19 — Portainer container management UI

**Status after session:** on-track

### Completed

- [x] `DP-T-010` — Added the loopback-only Portainer CE 2.45.6 operator console (`CNT-PORTAINER`/`CMP-CONSOLE`, `REL-ENG-PORTAINER-01`) in the `apps` profile with Docker socket/Durable `data/portainer` state and `admin/admin` local placeholder; D4 sidecar/views/tickets, compose/env examples, spike page, version matrix, README and planning artifacts updated before/with implementation.
- [x] Verified `docker compose config -q`, Portainer API status `200` (`127.0.0.1:9002`), HTTPS UI `200` (`127.0.0.1:9443`) and `admin/admin` API auth JWT; D4 doctor/linter/assurance/conformance/docs build green.

### Evidence Added

- `EVD-DP-PORTAINER-01`: compose config, Portainer API/UI/auth verification, D4/docs workspace checks.

## 2026-12-19 — Local control-plane identity/UC integration and end-to-end base lifecycle drill

**Status after session:** on-track

### Completed

- [x] `DP-T-005` — Added local reference Dex static users with project-profile `groups` claims (`alice` builder, `bob` deployer, `carol` approver, `viewer` viewer; local placeholder password), password/auth-code support, public `control-plane` PKCE client and six product service-principal clients (`product-orders-*`, `product-catalog-*`, `product-analytics-*`) with `clientCredentialsClaims.groups`; preserved existing `svc-platform`/`svc-serving`/`svc-agents` and Portal/chaos RBAC; added config tests and updated `compose/verify/governance/verify-idp.sh` (9/9 passed including human and product group claims).
- [x] `DP-T-007` (product-principal UC portion) — Extended `compose/init/governance/provision-uc-authz.sh` to create UC identities/grants for product deploy/runtime principals via Dex token exchange (18 passed, 0 failed) and verified the control plane applies/rolls back governed UC/Iceberg tables with product runtime SELECT grants and no shared `svc-platform` credentials. Automated read-only trust/lineage observation feed and finer per-schema scoping remain open.
- [x] `DP-T-009` — Verified the base working control plane end to end against the platform stack: project/workspace/two service principals/two linked governed database assets -> trust observations -> deterministic plan -> Flowable approval/apply as `product-orders-runtime` -> UC table/property/grant verification -> trusted/fresh catalog observation -> approval/rollback -> UC tables and empty namespace removed -> project metadata deleted. Browser-style OIDC Authorization Code + PKCE login through Dex to the control-plane callback and API auth also passed.
- [x] Updated D4 sidecar relationships `REL-CONTROL-PLANE-IDP-01` and `REL-CONTROL-PLANE-UC-01` to `active`, decision DEC-DP-029, integration spike §8, planning tasks/plan/status, EWP/execution/evidence and generated views/tickets; added Dex/control-plane config test coverage.

### In Progress

- [ ] `DP-T-007` — automated read-only catalog/lineage/freshness/quality/health observation feed and finer per-schema product-principal scoping.

### Blocked / Decisions Needed

- None.

### Next Session

1. Implement automated read-only platform trust/lineage/freshness/quality/health observation feed for control-plane trust snapshots (`DP-T-007`).
2. Add control-plane OTLP collector ingestion/dashboards/alerts and OpenBao production hardening (`DP-T-006`).
3. Adopt upstream D4 v2.9.0 in data-platform (`DP-T-008`); continue control-plane Stage 6+ asset adapters and physical targets.

### Evidence Added

- `EVD-DP-CPINT-01`: 75 host tests passed (109 skipped), `compose/verify/governance/verify-idp.sh` 9/9, `compose/init/governance/provision-uc-authz.sh` 18/0, live control-plane e2e drill `E2E-OK` (plan hash `08b65a84bd9ed827541d34b529047f7af74067ae0554fbc269e9d9b6c891f03e`, apply `dep-37e4867e9bc14814`, rollback `dep-573dfa7158f840cf`), PKCE login verified, compose configs valid, D4/doc checks green.

## 2026-12-19 — KeyVault broker, compose start/restart reliability and planning tracking baseline

**Status after session:** on-track

### Completed

- [x] `DP-T-001` — Provider-neutral KeyVault broker sidecar (`CNT-KEYVAULT`) with OpenBao 2.7.4 first backend, OIDC auth/allowlists/prefix scoping, provider adapter swap seam, DEC-DP-030 and spike/nav/version/D4 updates; broker tests added.
- [x] `DP-T-002` — Compose start/restart reliability: added restart policies, `COMPOSE_PROFILES=apps,compute,keyvault` in `.env.example`, consistent OpenBao token fallback, fixed `supabase-storage` healthcheck; verified `docker compose restart` and `stop`/`start` leave all 49 long-running containers running/healthy with 5 init containers exited 0.
- [x] `DP-T-004` — Established the missing data-platform planning/tracking baseline: `plan.md`, `tasks.md`, `progress.md`, `platform.ewp.yaml`, `platform.evidence.yaml`, `platform.execution.yaml`, nav/README/status links, D4-first rule in AGENTS/standards and CI validation for platform artifacts.
- [x] Added provider-neutral keyvault integration boundary in control-plane (`HttpSecretBrokerClient`, no direct OpenBao SDK), linked via `DEC-CP-012` and updated control-plane integration docs; control-plane Stage 3/4 delivered separately.

### In Progress

- None.

### Blocked / Decisions Needed

- None.

### Next Session

1. Complete remaining control-plane integration platform work (`DP-T-005` Dex groups/product principals, `DP-T-006` OTLP collector dashboards + OpenBao hardening, `DP-T-007` UC product-principal grants/trust observations).
2. Adopt upstream D4 v2.9.0 in data-platform (`DP-T-008`) with tabbed docs/CSS checks.
3. Continue control-plane Stage 5 React/TypeScript UI and Stage 6+ adapters.

### Evidence Added

- `EVD-DP-KEYVAULT-01`: 73 host tests passed (109 skipped), keyvault broker provider/API tests, compose start/restart verification, strict docs build clean, D4 drift/assurance/conformance/linter green.
- Control-plane v0.3.0 tagged and pushed (`a7fc7e8`); data-platform KeyVault/compose commits pushed (`a913bfb`, `725d5cc`).


## 2026-12-20 — Zava Gold reporting semantic model and Grafana datasource (delivered, DP-T-020 / EWP-DP-ZAVAREPORT-01)

**Status after session:** delivered — Gold reports queryable through Cube and Grafana

### Completed

- [x] Added Cube models `zava_sales` (fact_sales + store/product/category/date dimensions) and `zava_inventory` (fact_inventory + dimensions) with report metrics/dimensions.
- [x] Provisioned Grafana PostgreSQL datasource `cube-sql` to Cube SQL and wired `CUBE_SQL_USER`/`CUBE_SQL_PASSWORD` in compose.
- [x] Refreshed expired UC service tokens affecting Trino, verified live Gold query, report validation and Zava Test 12.
- [x] Updated tests/evidence/D4/docs; host tests, compose config, docs build and D4 gates green.

### Evidence Added

- `EVD-DP-ZAVAREPORT-01`: model/datasource tests, live Trino/Cube/Grafana and report validation checks, Zava Test 12.


## 2026-12-21 — Local Git provider credential seeding (delivered, DP-T-021 / EWP-DP-ZAVAGITSECRET-01)

**Status after session:** delivered — local Forgejo token seeded into OpenBao for control-plane proposals

### Completed

- [x] Added `scripts/delivery/seed_git_provider_secrets.py` and compose `git-provider-secret-init` service seeding `control-plane/git/forgejo/token` from `GIT_FORGEJO_TOKEN` (optional gitea token) with clean skip if unset and fail-closed retries.
- [x] Documented `GIT_FORGEJO_TOKEN` and broker path in env example/delivery guides; wired deployment-api dependency when configured.
- [x] Added unit/compose tests; verified live OpenBao seed and Zava Git-integrated proposal flow.
- [x] Updated D4 sidecar/docs/evidence and gates.

### Evidence Added

- `EVD-DP-ZAVAGITSECRET-01`: seeding/unit/compose tests and live Git proposal verification.


## 2026-12-21 — Local credentials page and Portal Git/CI overview UI (delivered, DP-T-022 / EWP-DP-PORTALGIT-01)

**Status after session:** delivered — centralized local logins page and Portal repos/pipelines UI

### Completed

- [x] Added docs `reference/local-credentials.md` (nav/home/getting-started links) with usernames/passwords and service credential placeholders for all stack systems.
- [x] Added loopback Platform Portal `/git` and `/api/git` read-only Git/CI overview for Forgejo repos and Woodpecker repos/pipelines plus native UI links; tokens stay server-side/redacted.
- [x] Persisted local Woodpecker API token in git-ignored `.cache/gitci/woodpecker.env`, wired Portal env/mount, added tests/evidence/docs and verified live UI/endpoint.
- [x] D4 sidecar/docs/gates updated.

### Evidence Added

- `EVD-DP-PORTALGIT-01`: credentials page checks, Portal Git/CI tests, live `/git` endpoint and docs build.


## 2026-12-21 — External Forgejo/Woodpecker OAuth sign-in (delivered, DP-T-023 / EWP-DP-GITOAUTH-01)

**Status after session:** delivered — browser sign-in redirects to external loopback URL and pipelines still clone internally

### Completed

- [x] Set Forgejo `ROOT_URL` and Woodpecker `WOODPECKER_EXPERT_FORGE_OAUTH_HOST` to `FORGEJO_PUBLIC_URL` (`http://forgejo.localhost:13030`), with a compose network alias so server-side OAuth token exchange resolves inside the Woodpecker container while browsers use loopback.
- [x] Kept Forgejo published only on `127.0.0.1:13030`; moved internal Forgejo/Woodpecker service URLs to port `13030`, registered external and internal OAuth redirect URIs, and kept webhook target internal.
- [x] Added `WOODPECKER_ENVIRONMENT` `GIT_CONFIG_*` URL rewrites so pipeline clone steps rewrite `forgejo.localhost:13030` (and `127.0.0.1:13030`) to internal `forgejo:13030`; verified fresh repo activation clones external clone URL and pipeline succeeds.
- [x] Updated Portal/Forgejo links, docs, verification scripts, tests and D4 planning/decision/evidence artifacts.

### Evidence Added

- `EVD-DP-GITOAUTH-01`: config/Portal/OAuth/browser and live fresh-clone pipeline checks.
