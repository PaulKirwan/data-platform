# Progress Log: PLAN-DP-01

**Related:** [Plan](plan.md) · [Tasks](tasks.md) · [Status](status.md) · [Architecture](../architecture/index.md) · [Decisions](../decisions.md)

**Subject:** PLAN-DP-01
**Rule:** Add a dated entry at the top for every work session. Never delete
entries; corrections are new entries referencing the old one.

---

## 2026-12-19 (latest) — D4 v2.11.0 adoption, Alembic naming and anatomy theme

**Status after session:** on-track

### Completed

- [x] `DP-T-008` (D4-first) — Vendored the D4 v2.11.0 compiler, linter, schema and skill (`tools/`, `d4_linter.py`, `schema/`, `skills/d4/SKILL.md`); the project `scripts/compile-all.py` keeps its relative-depth check mode.
- [x] Renamed product display names to Alembic: sidecar `system.name` and the control-plane external, README, docs, site title/description/copyright, compose display names (Metabase, Supabase SMTP/organization/project), docs MCP title and instruction text, web-app title/eyebrow/footer and the layered-stack SVG. Traceability IDs, repository names and infrastructure identifiers are unchanged; `compose/verify-docs.sh` and `compose/setup-metabase.sh` were updated to the new name.
- [x] Adopted the v2.11 anatomy candidate as the project theme (`themes/anatomy.yaml`: white class cards on a tinted canvas, reader-first left-aligned anatomy, chip edge labels, muted slate connectors) with `node_width: 340`; `d4.config.yaml` points at it. A `node_height: 120` trial cleared the new `D4-L058` vertical-fit warnings but pushed `L2-data` past the hard viewport, so the default height is kept and the seven warnings are accepted.
- [x] Adopted the v2.11 page template with the `d4-docs.css` recipe (`docs/stylesheets/d4-docs.css`, added to `extra_css`); corrected the Structurizr tab caption, which still claimed the render does not use the D4 theme.
- [x] Regenerated all 106 targets and tickets, re-exported the 21 Draw.io SVGs and re-rendered the PlantUML and Structurizr SVGs; docs site build clean (`svg_blocks=22 format_tabs=6`).

### In Progress

- None.

### Blocked / Decisions Needed

- None.

### Next Session

1. Rebuild and restart the `docs` / `docs-mcp` containers so the running site and MCP serve the renamed, regenerated documentation, then run `compose/verify-docs.sh`.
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
  documented in `docs/spikes/portainer.md` and the version matrix.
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
section of `docs/spikes/portainer.md`).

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

- [x] `DP-T-005` — Added local reference Dex static users with project-profile `groups` claims (`alice` builder, `bob` deployer, `carol` approver, `viewer` viewer; local placeholder password), password/auth-code support, public `control-plane` PKCE client and six product service-principal clients (`product-orders-*`, `product-catalog-*`, `product-analytics-*`) with `clientCredentialsClaims.groups`; preserved existing `svc-platform`/`svc-serving`/`svc-agents` and Portal/chaos RBAC; added config tests and updated `verify-idp.sh` (9/9 passed including human and product group claims).
- [x] `DP-T-007` (product-principal UC portion) — Extended `provision-uc-authz.sh` to create UC identities/grants for product deploy/runtime principals via Dex token exchange (18 passed, 0 failed) and verified the control plane applies/rolls back governed UC/Iceberg tables with product runtime SELECT grants and no shared `svc-platform` credentials. Automated read-only trust/lineage observation feed and finer per-schema scoping remain open.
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

- `EVD-DP-CPINT-01`: 75 host tests passed (109 skipped), `verify-idp.sh` 9/9, `provision-uc-authz.sh` 18/0, live control-plane e2e drill `E2E-OK` (plan hash `08b65a84bd9ed827541d34b529047f7af74067ae0554fbc269e9d9b6c891f03e`, apply `dep-37e4867e9bc14814`, rollback `dep-573dfa7158f840cf`), PKCE login verified, compose configs valid, D4/doc checks green.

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
