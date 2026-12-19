# Plan: Data Platform Operations, Integration and Governance Delivery

**Related:** [Tasks](tasks.md) · [Progress log](progress.md) · [Status](status.md) · [Generated tickets](tickets.md) · [Decisions](../decisions.md) · [Architecture](../architecture/index.md) · [`system.arch.yaml`](../../system.arch.yaml)

**Plan ID:** PLAN-DP-01
**Status:** in-progress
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
  [`docs/spikes/control-plane-integration.md`](../spikes/control-plane-integration.md).
  **Delivered (`DP-T-005`, `DP-T-009`):** local reference Dex static users with
  OIDC `groups` claims, public `control-plane` PKCE client, per-product
  service-principal clients with client-credentials group claims, UC product
  principal identity/privilege provisioning, and a live control-plane
  create -> plan -> approve -> apply -> verify -> rollback -> teardown drill
  against the platform stack. `DP-T-007` product-principal UC grants are
  verified; automated trust/lineage observation feed and finer per-schema
  scoping remain; OTLP collector dashboards/hardening remain `DP-T-006`.
- **Verification:** `tests/test_keyvault_broker.py`; broker auth/prefix/error
  tests; `tests/test_control_plane_integration_config.py`; `verify-idp.sh`
  (9/9), `provision-uc-authz.sh` (18/0) and live control-plane e2e drill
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
  12-character admin login; `scripts/build-docs.sh` strict build clean.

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

## 4. Rollout and verification gates

- [x] Planning/tasks/progress/EWP/evidence/execution and tickets/docs links
  remain maintained for the KeyVault and compose increments.
- [x] Compose start/restart reliability verified across all profiles.
- [x] Portainer management UI added to the stack (D4-first) and verified on loopback.
- [x] Host tests, docs build, D4 doctor/linter/drift/assure/conformance green.
- [x] Phase A local reference OIDC groups/PKCE/product principals, UC product-principal grants and base control-plane lifecycle verified end to end (`DP-T-005`, `DP-T-009`).
- [ ] Phase A remaining OTLP collector dashboards/OpenBao hardening (`DP-T-006`) and automated trust/lineage observation feed (`DP-T-007`).
- [ ] Phase C D4 v2.9.0 adoption complete.
- [ ] Phase D hardening and release checklist complete.

## 5. Risks

| Risk | Mitigation |
| :--- | :--- |
| Planning artifacts drift from implementation | Require plan/tasks/progress/EWP/evidence/ticket updates in every increment and CI validation. |
| Compose profiles or failed services leave the stack partially offline | `COMPOSE_PROFILES` default, restart policies, healthchecks and start/restart verification. |
| KeyVault provider coupling or secret leakage | Broker provider interface, OIDC/prefix scoping, redaction, no value logging, swap adapter tests. |
| OIDC/OTLP/UC integration gaps block control-plane deployments | Tracked in `DEC-DP-029` and `docs/spikes/control-plane-integration.md`; implement additively behind contracts. |
