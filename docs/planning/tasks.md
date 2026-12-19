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
  - [x] Swappable `SecretProvider` interface with OpenBao 2.7.4 KV v2 adapter (`apps/keyvault_broker/provider.py`)
  - [x] Compose OpenBao internal-only + loopback broker service; defaults/placeholders safe; DEC-DP-030, spike page/nav, version matrix, D4 model updated before implementation
  - [x] Tests: `tests/test_keyvault_broker.py` (broker auth/prefix/error + OpenBao adapter) green
- **Notes:** Production OpenBao hardening tracked as `DP-T-006`.

### [DP-T-002] Compose start/restart brings all platform containers online

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM` / `compose/docker-compose.yml`, `docs/user/getting-started.md`
- **Depends on:** DP-T-004 (D4-first docs)
- **Acceptance:**
  - [x] `COMPOSE_PROFILES=apps,compute,keyvault` in `.env.example` so plain `docker compose up/start/restart` include all app/compute/keyvault services
  - [x] Long-running services `restart: unless-stopped`; one-shot init services `on-failure` and exit 0; ingest job explicit `no`
  - [x] Consistent OpenBao dev token placeholder for openbao/keyvault-broker; fixed `supabase-storage` healthcheck IPv4 probe
  - [x] Verified `docker compose restart` and `stop`/`start`: all 49 long-running services running/healthy, 5 init containers exited 0; strict docs build clean
- **Notes:** One-shot init containers remain exited 0 by design; they re-run when started and seed state idempotently.

### [DP-T-005] Dex OIDC security-group claims and per-product service principals

- **Status:** todo
- **Traceability:** `REL-CONTROL-PLANE-IDP-01`, `DEC-DP-029`, `docs/spikes/control-plane-integration.md` §1
- **Depends on:** DP-T-001
- **Acceptance:**
  - [ ] Dex/OIDC emits `groups` security-group claims mapped to control-plane project profiles while preserving Portal/chaos RBAC
  - [ ] Per-product service principals (deploy/runtime/serve) with client-credentials tokens and scoped audiences; no shared-secret regressions
  - [ ] `compose/verify-idp.sh` and governance evidence updated
- **Notes:** Platform integration follow-up required before control-plane end-to-end OIDC.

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

- **Status:** todo
- **Traceability:** `REL-CONTROL-PLANE-UC-01`, `DEC-DP-029`, `docs/spikes/control-plane-integration.md` §3-4
- **Depends on:** DP-T-005
- **Acceptance:**
  - [ ] Product deploy principals obtain scoped UC/Iceberg grants through Dex token exchange (no shared `svc-platform` credentials for product deployments)
  - [ ] Read-only catalog/lineage/freshness/quality/health observations expose a stable contract for control-plane `POST /api/v1/trust/snapshots`
  - [ ] Verification evidence recorded in `docs/spikes/control-plane-integration.md` and updated tests

## Phase B — Documentation and governance (current tracking baseline)

### [DP-T-004] D4-first governance and planning/tracking baseline

- **Status:** done
- **Traceability:** `SYS-DATA-PLATFORM` / `DEC-DP-030`
- **Acceptance:**
  - [x] D4 sidecar/docs updated before building KeyVault broker; D4-first rule added to AGENTS/standards
  - [x] Maintain plan/tasks/progress docs, EWP/evidence/execution artifacts, status and generated tickets for each increment
  - [x] Update nav/docs build and CI to validate platform EWP/evidence/execution artifacts
- **Notes:** Corrects the earlier gap where data-platform relied on `status.md`/spike pages without dedicated plan/tasks/progress tracking.

### [DP-T-008] Adopt upstream D4 v2.9.0 tooling and page-template/CSS changes

- **Status:** todo
- **Traceability:** `SYS-DATA-PLATFORM` / `docs/versions.md`
- **Depends on:** DP-T-004
- **Acceptance:**
  - [ ] Vendor v2.9.0 tooling/schema/scripts preserving tabbed diagram site behavior; copy publishing CSS recipe; recompile pages and verify docs build/MCP
  - [ ] Update plan/tasks/progress/evidence/versions docs and rerun all D4/test gates
- **Notes:** Control-plane repo already upgraded to v2.9.0; data-platform remains on v2.3.1 pending this task.

## Summary

| Metric | Count |
| :--- | :--- |
| Total tasks | 7 |
| Done | 3 |
| In progress | 0 |
| Todo | 4 |
| Blocked | 0 |

## Done definition

- [x] Task acceptance criteria checked with code/tests/docs
- [x] D4 sidecar/docs/annotations and generated views/tickets consistent
- [x] D4 doctor, contracts, agents, runtime/drift, assurance, conformance and linter checks green
- [x] Plan/tasks/progress/EVP/evidence/execution artifacts updated/committed with each increment
