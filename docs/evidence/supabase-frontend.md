# Supabase BaaS web application

- date: 2026-12-18
- scope: `CNT-WEBAPP` (`CMP-SPA`), `REL-WEBAPP-SUPABASE-01`,
  `REL-PORTAL-WEBAPP-01`, `REL-WEBAPP-TELEMETRY-01`
- decision: `DEC-DP-028`
- verification: `compose/verify/serving/verify-apps.sh`, `src/alembic_platform/serving/webapp/smoke.mjs`,
  `compose/verify/docs/verify-docs.sh`

## What it is

A loopback-only single-page front end that consumes the self-hosted Supabase
BaaS APIs directly through the Envoy gateway, without using Supabase Studio or
the service-role key in the browser:

- **Auth (GoTrue)** — email signup and password sign-in via
  `POST /auth/v1/signup` and `POST /auth/v1/token?grant_type=password`;
  sessions are kept in `localStorage` with an in-page sign-out.
- **REST (PostgREST)** — reads the mirrored Unity Catalog inventory from
  `public.platform_tables` through `GET /rest/v1/platform_tables` using the
  publishable anon key before login and the user's access token afterward,
  with client-side filtering by table/schema/name.
- **Edge Functions** — invokes `GET /functions/v1/hello` through the gateway
  and shows the returned JSON.

The app is a static HTML/CSS/ES-module client served by `nginx:1.29.8-alpine`
on `127.0.0.1:13005`. Its entrypoint renders `/config.js` from
`SUPABASE_URL` and `SUPABASE_ANON_KEY` at container start, so no API key is
baked into the image or repository. The Platform Portal links to it as
**BaaS web app**, and the container gallery includes the `CNT-WEBAPP` tile.

## Files

- `src/alembic_platform/serving/webapp/Dockerfile` — nginx image with static assets and entrypoint.
- `src/alembic_platform/serving/webapp/entrypoint.sh` — renders runtime `config.js` from environment.
- `src/alembic_platform/serving/webapp/public/index.html`, `styles.css`, `app.js` — the SPA.
- `src/alembic_platform/serving/webapp/smoke.mjs` — imports the same client functions and exercises
  signup, sign-in, catalog read and Edge Function invocation against the live
  Supabase gateway.
- `compose` service `webapp` (profiles `apps`) with health check and loopback
  port `127.0.0.1:13005`.
- `iac/observability/otel/infra-targets.yaml` target `webapp` for logs, container gauges and an
  HTTP availability probe.

## Design notes

- Vanilla ES modules and `fetch` keep the image dependency-free and offline
  friendly; no npm/CDN runtime dependency is needed.
- The publishable anon key is safe to expose to the browser; the service-role
  key stays in `compose/.env` and is used only by `sync_catalog.py`.
- The app calls the public gateway URL (`http://127.0.0.1:54321`) from the
  browser, while the Node smoke test uses the internal service URL
  (`http://supabase-gateway:8000`) on the Compose network.
- The bootstrap signup session flow relies on the reference GoTrue
  `GOTRUE_MAILER_AUTOCONFIRM=true` setting; no email confirmation is required.

## Verification

| Check | Result |
| :--- | :--- |
| `compose/verify/serving/verify-apps.sh` | **83 passed, 0 failed**, including BaaS web app page, runtime config, Node client smoke flow and portal link |
| Static page (`http://127.0.0.1:13005/`) | nginx serves `index.html` with Auth forms, catalog table and Edge Function panel |
| Runtime config (`/config.js`) | contains the public gateway URL and `SUPABASE_ANON_KEY` injected at container start; no key in git/image |
| Frontend client smoke (`node src/alembic_platform/serving/webapp/smoke.mjs`) | `WEBAPP-SMOKE-OK tables=12`: signup → sign-in → anon catalog read → authenticated catalog read → hello Edge Function using the same exported ES-module functions as the browser |
| CORS | Envoy preflights allow `http://127.0.0.1:13005` for Auth/PostgREST; `hello` Edge Function returns CORS headers and handles `OPTIONS` |
| Portal | `Jump to → BaaS web app` card points to `http://127.0.0.1:13005`; gallery has 28 tiles including the `CNT-WEBAPP` webapp icon |
| Docs | `scripts/docs/build-docs.sh` strict build passes (`svg_blocks=22`); `compose/verify/docs/verify-docs.sh` **19 passed, 0 failed** |
| D4 | doctor ok (106 active nodes, 192 relationships); compile check clean; tickets fresh/0 open; linter **0 errors, 57 warnings**; policy/conformance conformant (0 errors, 36 assurance warnings) |

The smoke test is run from the repo checkout inside the Compose network via
`node:22-slim` (test-only runtime; the web app image itself is static nginx):

```bash
docker run --rm --network data-platform_default \
  -v "$PWD/src/alembic_platform/serving/webapp:/app:ro" -w /app \
  -e SUPABASE_URL=http://supabase-gateway:8000 \
  -e SUPABASE_ANON_KEY="$(grep '^SUPABASE_ANON_KEY=' compose/.env | cut -d= -f2-)" \
  node:22-slim node smoke.mjs
```

The smoke run creates a unique `webapp-smoke-<timestamp>@data-platform.local`
user in Supabase Auth each time; no secrets are printed.

## Limits

- Loopback HTTP reference only; no TLS, SSO, email verification or password
  reset mail flow.
- The app reads `public.platform_tables`; it does not write application data
  or expose Storage/Realtime UI yet.
- No frontend framework/build toolchain; the SPA is intentionally small and
  testable via shared ES-module functions.
