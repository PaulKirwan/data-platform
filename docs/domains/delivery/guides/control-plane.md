# Platform Portal, chaos API and Alembic Control Plane

There are two separate surfaces with “control plane” in their history:

1. The **Platform Portal** at <http://127.0.0.1:8005> is the platform's
   operations front door: it triggers allow-listed Dagster jobs, rebuilds the
   ontology graph, launches recovery drills and starts/stops/restarts compose
   services.
2. The **Alembic Control Plane** (`SYS-CONTROL-PLANE`) is the separate
   `data-platform-control-plane` repository: a multi-product governance,
   Git proposal and UI-managed promotion application (API `127.0.0.1:8100`, UI
   `127.0.0.1:8101`). Its architecture is published under
   [Control plane architecture](../control-plane/index.md).

This page documents the Platform Portal/chaos API. Never expose either surface
beyond loopback.

## Platform Portal authentication

Get a Dex service token for the operator identity (`svc-platform` is the
reference operator):

```bash
cd compose
set -a; source .env; set +a
TOKEN=$(curl -fsS -X POST http://127.0.0.1:5556/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d "grant_type=client_credentials&client_id=svc-platform&client_secret=${DEX_PLATFORM_CLIENT_SECRET}&scope=openid" \
  | jq -r .access_token)
```

`svc-serving` and `svc-agents` tokens have the viewer role and can inspect
status but receive `403` on mutating actions. Missing or invalid tokens receive
`401`.

## Status, jobs and drills

```bash
# Status + live orchestrator/chaos inventory
curl -fsS http://127.0.0.1:8005/api/control/status \
  -H "Authorization: Bearer $TOKEN" | jq

# Launch an allow-listed Dagster job
curl -fsS -X POST http://127.0.0.1:8005/api/control/jobs/export_job \
  -H "Authorization: Bearer $TOKEN" | jq

# Start a recovery drill through the chaos API
DRILL=$(curl -fsS -X POST http://127.0.0.1:8005/api/control/drills/dagster \
  -H "Authorization: Bearer $TOKEN" | jq -r .id)
curl -fsS "http://127.0.0.1:8005/api/control/drills/runs/$DRILL" \
  -H "Authorization: Bearer $TOKEN" | jq

# Start/stop/restart a compose service
curl -fsS -X POST http://127.0.0.1:8005/api/control/services/ontology-api/restart \
  -H "Authorization: Bearer $TOKEN" | jq
```

Allow-listed jobs are `smoke_job`, `export_job`, `reconcile_job`,
`maintenance_job`, `ontology_rebuild_job` and `daily_platform`. Available drills
are `uc`, `kafka`, `lakehouse`, `spark-connect` and `dagster`.

## Ontology rebuild job

Dagster's `ontology_rebuild_job` (and the daily schedule) posts to the ontology
API `/rebuild` endpoint using a Dex service token. The ontology API verifies the
caller has the operator role before rebuilding the SQLite graph from Unity
Catalog metadata and the Ossie models.

## Limits and evidence

The reference tenant uses shared service identities rather than per-person
authorization. Do not expose the Portal, Dagster or chaos API beyond loopback.
See [`docs/evidence/control-plane.md`](../../../evidence/control-plane.md) for
verification evidence and RBAC details, and
[control-plane architecture](../control-plane/index.md) for the separate governance
application.
