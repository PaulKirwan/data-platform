# BaaS web application

The **BaaS web app** is a small single-page front end that uses the
self-hosted Supabase backend directly — Auth, PostgREST and Edge Functions —
rather than the Supabase Studio admin console.

Open it at <http://127.0.0.1:13005> (also linked from the Platform Portal as
**BaaS web app**). It is served by nginx and reads its runtime Supabase URL and
publishable anon key from `/config.js`, generated when the container starts
from `SUPABASE_URL` and `SUPABASE_ANON_KEY` in `compose/.env`. No API keys are
baked into the image.

## What you can do

1. **Create an account and sign in.** The Auth panel calls GoTrue
   `POST /auth/v1/signup` and `POST /auth/v1/token?grant_type=password`.
   Signup returns a session immediately in the reference stack because
   `GOTRUE_MAILER_AUTOCONFIRM=true`. The session is stored in browser
   `localStorage`; **Sign out** clears it.
2. **Browse the catalog mirror.** The Catalog panel reads
   `public.platform_tables` from PostgREST via `GET /rest/v1/platform_tables`
   using the anon key before login and your user access token after login. It
   shows the Unity Catalog inventory synchronized by
   `src/alembic_platform/serving/supabase/sync_catalog.py`, with a search filter.
3. **Call the Edge Function.** The Edge Function panel invokes
   `GET /functions/v1/hello` through the gateway and displays the response.

The app never receives the service-role key; only the publishable anon key
and the signed-in user's access token are sent from the browser.

## Configuration and operation

| Item | Value |
| :--- | :--- |
| URL | `http://127.0.0.1:13005` |
| Container | `webapp` (`apps` profile) |
| Runtime Supabase URL | `SUPABASE_PUBLIC_URL` (`http://127.0.0.1:54321` by default) |
| Browser key | `SUPABASE_ANON_KEY` from git-ignored `compose/.env` |
| Static files | `src/alembic_platform/serving/webapp/public/` |
| Smoke test | `node src/alembic_platform/serving/webapp/smoke.mjs` with `SUPABASE_URL` / `SUPABASE_ANON_KEY` |

Start it with the app stack:

```bash
cd compose
docker compose --profile apps --profile compute up -d supabase-db supabase-gateway webapp
```

The gateway routes used by the app are `/auth/v1/*`, `/rest/v1/*` and
`/functions/v1/*`; CORS is enabled in the reference Envoy configuration for
loopback origins.

## Limits

- Loopback HTTP only; no TLS, SSO, email verification or password-reset mail
  flow.
- Reads the catalog mirror table only; no write UI and no Storage or Realtime
  UI yet.
- The catalog mirror must have been populated (`sync_catalog.py`) for the table
  browser to show rows.
