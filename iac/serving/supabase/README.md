# Vendored Supabase self-hosted configuration

These files are adapted from the official Supabase self-hosted Docker Compose
configuration snapshot `supabase/supabase@c61423c` (Apache-2.0, see the
upstream `LICENSE`):

- `volumes/api/envoy/*` — Envoy gateway config and entrypoint (routing and
  apikey/basic-auth policy);
- `volumes/db/*.sql` — Supabase PostgreSQL init scripts, plus
  `platform.sql` added by this project for `public.platform_tables`;
- `volumes/functions/*` — Edge Runtime main worker and the local `hello`
  function (simplified for the reference harness);
- `volumes/realtime/docker-entrypoint.sh` — single-node Realtime entrypoint;
- `volumes/pooler/pooler.exs` — Supavisor tenant bootstrap.

Image versions are pinned in `compose/docker-compose.yml` and recorded in
`docs/reference/versions.md`. The upstream extracts `volumes/db`, `volumes/api/envoy`,
`volumes/functions`, `volumes/pooler`, `volumes/realtime` and
`volumes/storage`/`snippets` (the latter two are replaced with bind-mounted
`data/supabase/` directories by this project). `postgres-config/` is a copy of
the pinned `supabase/postgres:17.6.1.136` `/etc/postgresql-custom` tree,
seeded into `data/supabase/db-config/` by `supabase-db-init` so pgsodium can
persist its key on the host bind mount.
