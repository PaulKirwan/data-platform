# Progress Log: PLAN-DP-01

**Related:** [Plan](plan.md) · [Tasks](tasks.md) · [Status](status.md) · [Architecture](../architecture/index.md) · [Decisions](../decisions.md)

**Subject:** PLAN-DP-01
**Rule:** Add a dated entry at the top for every work session. Never delete
entries; corrections are new entries referencing the old one.

---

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
