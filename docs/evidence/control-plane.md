# Orchestration control plane and chaos API

- date: 2026-12-15
- scope: `CNT-PORTAL.CMP-CONTROL`, `REL-ORCH-ONTOLOGY-01`,
  `REL-CHAOS-ORCH-01`, `REL-PORTAL-ORCH-01`, `REL-PORTAL-CHAOS-01`
- verification: `compose/verify/serving/verify-apps.sh`, `compose/verify/compute/verify-orchestration.sh`,
  `tests/core/test_authz.py`

## What is active

### Ontology rebuild under the orchestrator (`REL-ORCH-ONTOLOGY-01`)

`src/alembic_platform/compute/orchestration/definitions.py` adds `ontology_rebuild_job` and appends
`rebuild_ontology` to `daily_platform`. The op obtains a Dex
client-credentials token for `svc-platform`, calls
`POST http://ontology-api:8004/rebuild` with a bearer token, and records
orchestration telemetry. `src/alembic_platform/semantics/ontology/api.py` verifies the token through Dex
userinfo, requires the operator role, rebuilds the SQLite graph from UC
metadata and Ossie models, and emits an audit record. The existing
`src/alembic_platform/semantics/ontology/build.py` CLI keeps the same `ONTOLOGY-OK` output.

### Chaos API and Dagster crash drill (`REL-CHAOS-ORCH-01`,
`REL-PORTAL-CHAOS-01`)

- `scripts/operations/drill.sh` adds drill 8: kill `dagster` and `dagster-daemon`, prove
  the webserver is down, restart both, wait for `/server_info`, verify
  `daily_platform_schedule` is still registered, and confirm the daemon is
  running. The existing telemetry evidence emission covers the drill.
- `src/alembic_platform/operations/chaos/api.py` runs as compose service `chaos-api` (profile `apps`,
  loopback port `8010`) on the shared apps image with the Docker socket. It
  exposes:
  - `GET /health`;
  - `GET /drills` and `GET /drills/runs/{run_id}`;
  - `POST /drills/{name}` for `uc`, `kafka`, `lakehouse`, `spark-connect` and
    `dagster` (asynchronous run; `202` + run id);
  - `GET /services` and `POST /services/{name}/{start|stop|restart}`.
- Every chaos endpoint except `/health` validates the Dex bearer token;
  mutations require the operator role. Drill results emit OTLP logs, metrics,
  audit and a `chaos.drill.passed` gauge.

### Portal control plane (`CNT-PORTAL.CMP-CONTROL`,
`REL-PORTAL-ORCH-01`)

`src/alembic_platform/serving/portal/app.py` exposes:

| Endpoint | Role | Action |
| :--- | :--- | :--- |
| `GET /api/control/status` | viewer or operator | principal, allow-lists, live orchestrator and chaos API reachability |
| `GET /api/control/drills` | viewer or operator | chaos API drill list and recent runs |
| `GET /api/control/drills/runs/{run_id}` | viewer or operator | drill run status |
| `GET /api/control/services` | viewer or operator | compose service inventory |
| `POST /api/control/jobs/{job}` | operator | launch allow-listed Dagster job through GraphQL `launchRun` |
| `POST /api/control/drills/{drill}` | operator | start a chaos recovery drill via chaos API |
| `POST /api/control/services/{service}/{action}` | operator | start/stop/restart a compose service via chaos API |

The portal authenticates the Dex token at `/userinfo`, validates issuer and
expiry, and maps roles from audience/client claims and OIDC groups. In phase 1
`svc-platform` is the operator identity; `svc-serving` and `svc-agents` are
viewers and receive `403` on mutations. Unauthenticated calls receive `401`.
Every mutating action emits portal audit telemetry. The portal remains
loopback-only; no Docker socket is mounted into the portal process.

## RBAC model

Shared helpers live in `src/alembic_platform/core/authz.py`:

- `CONTROL_OPERATOR_CLIENTS` (default `svc-platform`);
- `CONTROL_VIEWER_CLIENTS` (default `svc-serving,svc-agents`);
- `CONTROL_OPERATOR_GROUPS` (default `platform-operators`);
- `CONTROL_VIEWER_GROUPS` (default `platform-viewers`);
- `DEX_USERINFO_URL` / `DEX_ISSUER` (default Dex on `http://dex:5556`).

Human login using the Dex mock/workstation connector can assign the operator
group without changing the policy code. Service identities remain shared in
phase 1; per-person propagation is the DEC-DP-014 upgrade path.

## Verification

| Check | Result |
| :--- | :--- |
| `tests/core/test_authz.py` | 5 passed (role mapping, token validation, expiry/issuer, viewer denial) |
| `compose/verify/compute/verify-orchestration.sh` | **7 passed, 0 failed** (includes anonymous 401, viewer 403, `ontology_rebuild_job` `ONTOLOGY-OK`) |
| `compose/verify/serving/verify-apps.sh` | **64 passed, 0 failed** (includes the 8 control-plane/chaos checks) |
| Portal control plane live | anonymous `401`, viewer `200` status, viewer mutation `403` |
| Operator job launch | `export_job` launched via GraphQL and completed `SUCCESS` |
| Portal/chaos API drills | `uc`, `kafka`, `lakehouse`, `spark-connect`, `dagster` all **passed** |
| Chaos API direct RBAC | anonymous `401`, viewer `403` |
| `d4` scan / linter | scan 0 missing/0 ghost (89 nodes, 159 relationships, 32 warnings); linter 0 errors, 52 warnings |
| `d4 assure` | pass, 6 sections, 0 errors, 35 warnings; drift clean (89 components, 139 dependencies) |
| `scripts/operations/drill.sh` | **15 passed, 0 failed** (new drill 8 for Dagster recovery) |


## Limits

- Dex client-credentials tokens have no person identity and are shared per
  service; RBAC is therefore service-level in phase 1.
- The chaos API can start/stop containers in the `data-platform` compose
  project. It is loopback-only and requires an operator token, but it remains
  a privileged internal service on the reference host.
- The portal's proxy calls use a short timeout; long drills run asynchronously
  in the chaos API and are polled by run id.
- `scripts/operations/drill.sh` remains the full durable-store drill suite; the API covers
  the bounded recovery drills exposed by the control plane.
