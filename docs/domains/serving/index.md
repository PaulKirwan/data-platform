# Serving & Applications

Curated data APIs, the self-hosted Supabase application backend, the BaaS web
application and the Platform Portal expose governed data and platform surfaces.

## Guides and operations

- [Lineage and Supabase](guides/lineage-supabase.md) — Supabase endpoints,
  gateway routes, Studio, credentials, catalog mirror and limits.
- [BaaS web application](guides/supabase-frontend.md) — user-facing app over
  Supabase Auth, PostgREST and Edge Functions (`127.0.0.1:13005`).
- Serving API: <http://127.0.0.1:8002/docs>; source under
  `src/alembic_platform/serving/api.py`.
- Platform Portal: `127.0.0.1:8005` — landing page, configuration registry and
  Dex/RBAC-gated platform operations ([control plane guide](../delivery/guides/control-plane.md)).

## Verification

- `compose/verify/serving/verify-apps.sh` exercises serving, Supabase, the BaaS
  app, portal, lineage and event-driven applications.

## Architecture

- [Serving app](../../architecture/L3-lineage.md) (lineage and serving view) ·
  [Supabase](../../architecture/L3-supabase.md) ·
  [BaaS web application](../../architecture/L3-webapp.md) ·
  [Platform Portal](../../architecture/L3-portal.md)
