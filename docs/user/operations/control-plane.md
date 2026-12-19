# Control plane and chaos API

> **Scope:** this page describes the **Platform Portal** operations control
> plane at <http://127.0.0.1:8005> (jobs/drills/services). The separate
> multi-product asset/deployment control plane (`SYS-CONTROL-PLANE`) lives in
> `../data-platform-control-plane`; platform-side requirements are in
> [`../../spikes/control-plane-integration.md`](../../spikes/control-plane-integration.md).

The Platform Portal exposes a small, IdP/RBAC-gated control plane at
<http://127.0.0.1:8005>. It can trigger allow-listed Dagster jobs, rebuild the
ontology graph, run recovery drills and start/stop/restart compose services.

## Authentication

Get a Dex service token for the operator identity (`svc-platform` is the
phase-1 operator):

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
`maintenance_job`, `ontology_rebuild_job` and `daily_platform`. Available
drills are `uc`, `kafka`, `lakehouse`, `spark-connect` and `dagster`.

## Ontology rebuild job

Dagster's `ontology_rebuild_job` (and the daily schedule) posts to the ontology
API `/rebuild` endpoint using a Dex service token. The ontology API verifies
the caller has the operator role before rebuilding the SQLite graph from Unity
Catalog metadata and the Ossie models.

## Limits

The reference host is loopback-only and uses shared service identities rather
than per-person authorization. Do not expose the portal, Dagster or the chaos
API beyond the loopback interface. See
[`../../spikes/control-plane.md`](../../spikes/control-plane.md) for the full
verification evidence and RBAC details.
