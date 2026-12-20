# BaaS Web App

A small user-facing single-page application that consumes the self-hosted
Supabase BaaS APIs through the Envoy gateway:

- GoTrue Auth signup and password sign-in (`/auth/v1`), with browser
  `localStorage` sessions;
- PostgREST reads of the Unity Catalog mirror `public.platform_tables`
  (`/rest/v1`) as anon or authenticated;
- Edge Function invocation (`/functions/v1/hello`).

The browser only ever receives `SUPABASE_URL` and the publishable
`SUPABASE_ANON_KEY` in runtime `/config.js`; `compose/.env` supplies the
service-role key only to the server-side catalog sync job.

## Run

```bash
cd compose
docker compose --profile apps --profile compute up -d supabase-db supabase-gateway webapp
```

Open <http://127.0.0.1:13005>. The Platform Portal also links to it as
**BaaS web app**.

## Smoke test

```bash
docker run --rm --network data-platform_default \
  -v "$PWD/src/alembic_platform/serving/webapp:/app:ro" -w /app \
  -e SUPABASE_URL=http://supabase-gateway:8000 \
  -e SUPABASE_ANON_KEY="$(grep '^SUPABASE_ANON_KEY=' compose/.env | cut -d= -f2-)" \
  node:22-slim node smoke.mjs
```

The smoke test imports the same exported functions as the browser module and
executes signup, sign-in, anon/authenticated catalog reads and the hello Edge
Function against the live gateway.

See `docs/domains/serving/guides/supabase-frontend.md` and
`docs/evidence/supabase-frontend.md`.
