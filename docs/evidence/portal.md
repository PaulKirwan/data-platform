# Platform Portal verification (DEC-DP-020)

- date: 2026-12-21 (updated for DEC-DP-039 Git/CI overview; earlier DEC-DP-034 branding/icon fixes; original 2026-12-06)
- service: `portal` (compose profile `apps`), `http://127.0.0.1:8005`

## Verified

| Check | Result |
| :--- | :--- |
| Landing page renders the system overview (name, description, counts, standards) | ✓ |
| Navigation cards: Grafana, Jupyter, Silo console, Serving/Semantic/Ontology API docs, Livy, UC REST | ✓ |
| Component gallery: one flip tile per container, name + technology-specific icon | ✓ |
| Click / keyboard activation spins a tile to the technology + role overview | ✓ |
| Reduced-motion mode disables the spin; tiles are real buttons with `aria-pressed` | ✓ |
| Vendored technology icons served from `/static/icons` (no runtime CDN), with Alembic logo for header/favicon and unknown fallback | ✓ |
| `/api/gallery` JSON (name, technology, icon, summary, full description) | ✓ |
| `/api/config`: 19 compose services with image, profiles, ports, env **keys only** | ✓ |
| Secret redaction: no `.env` values present in any response | ✓ |
| `/api/versions`: 18 rows parsed from the pinned matrix | ✓ |
| Sidecar metadata joined to compose via `ArchID` comments | ✓ |
| `/api/overview` JSON for tooling | ✓ |
| Portal links to Forgejo (`forgejo.localhost:13030`, bound on `127.0.0.1:13030`) and Woodpecker (`127.0.0.1:13032`) native UIs | ✓ |
| `/git` read-only Git & CI overview lists Forgejo repositories and Woodpecker repositories + recent pipelines | ✓ |
| `/api/git` returns provider reachability, repo/pipeline metadata and native links; no tokens/passwords exposed | ✓ |
| `/git` and `/api/git` fail gracefully with direct native links when credentials or `gitci` services are unavailable | ✓ |
| Woodpecker OAuth sign-in redirects to external `http://forgejo.localhost:13030`, not internal `forgejo:3000`; Forgejo OAuth token exchange reaches the compose service | ✓ |
| Fresh Woodpecker repository activation stores external clone URL and pipeline clones via internal `forgejo:13030` rewrite | ✓ |

## Design notes

- **Component gallery (`CMP-GALLERY`)**: tiles are generated from the D4
  sidecar, so name, technology stack, status, icon and role cannot drift from
  the architecture. The front shows the name and technology icon; clicking
  (or focusing and pressing Enter/Space) rotates the tile 180° to the
  technology and a concise role summary. The full description stays in the
  sidecar and `/api/gallery`, and is available as the tile's hover title.
- **Icons are vendored** under `src/alembic_platform/serving/portal/static/icons/`
  (Simple Icons CC0 brand marks plus custom glyphs) so the portal works offline.
  Mapping is explicit by container ID (including Trino, Portainer, KeyVault,
  Forgejo, Woodpecker CI and Platform Deployment) with a keyword fallback.
  The header, favicon and unknown-technology fallback use the Alembic platform
  logo (`src/alembic_platform/serving/portal/static/alembic-logo.png`),
  mirrored from the control-plane docs asset and shared with the docs site
  (`docs/assets/alembic-logo.png`) and control-plane UI. Gallery cards must
  resolve technology-specific icons and all referenced assets must be served;
  `compose/verify/serving/verify-apps.sh` checks the icon mapping and logo.
- **Reorg/container note (DEC-DP-034):** after the domain reorganization, the
  pre-reorg portal container still mounted the removed `apps/` tree and fell
  back to the generic platform glyph for every card. The compose service now
  mounts `src/` with `PYTHONPATH=/app/src`; recreate the portal container after
  path changes so the live page serves the technology-specific icons.
- **Role summaries** are sentence-bounded to 42 words for the tile back; the
  full text is never lost (API + sidecar).
- The read-only landing/registry core has no Docker socket. The control plane
  (`CMP-CONTROL`) is now active: `/api/control/*` requires a Dex bearer token,
  maps viewers/operators, launches allow-listed Dagster jobs and proxies chaos
  drills/service actions to the `chaos-api` container over the compose network.
  It remains loopback-only; no Docker socket is mounted into the portal. See
  [`control-plane.md`](control-plane.md).
- **Mount scope:** the repo is mounted read-only for live sidecar updates;
  `compose/.env` is masked and the app opens only the three configured input
  files plus its icon directory. The residual surface (any future secret file
  in the repo) is recorded in DEC-DP-020's mount-scope amendment.
- Configuration stays in sync: the portal reads `system.arch.yaml`,
  `compose/docker-compose.yml` and `docs/reference/versions.md` from **directory**
  mounts (`/repo`), not single-file mounts. A single-file bind mount pins the
  inode: when the sidecar is replaced atomically (git checkout, editor
  temp-file rename) the container keeps reading the stale copy and the
  landing page 500s until the container is recreated. Directory mounts
  re-resolve on every open, so replacements are picked up live. `compose/.env`
  is masked with `/dev/null` because the registry must never read secrets.
- Environment values are never returned; only keys. A regression assert in
  the verification greps for known secret values.

## Review follow-ups (architect 019 + operator feedback)

- **Secret key names redacted**: `/api/config` now returns public env keys,
  `secret_key_count`, and `<redacted:secret>` placeholders; the policy regex
  covers PASSWORD/SECRET/TOKEN/CREDENTIAL/ACCESS_KEY/PRIVATE_KEY. Verified
  that no secret key name (e.g. `MINIO_ROOT_PASSWORD`) appears in responses.
- **`REL-PORTAL-TELEMETRY-01`** added so the portal follows the
  "every instrumented container exports OTLP" rule.
- **Host port collision fixed**: Unity Catalog now publishes on
  `127.0.0.1:18080` (8080 is commonly shadowed by local AI tooling — a llama
  UI in practice). The portal links to the UC API path on 18080; host-side
  scripts, tests and deploy docs updated. In-network traffic is unchanged
  (`unitycatalog:8080`).
- **Landing-page typography**: the description renders as spaced paragraphs
  (max-width 80ch, line-height 1.7) instead of one wall of text.
- Chaos drill re-run after the port change: 6/6.

## Incident: stale sidecar mount (2026-12-06)

The portal returned 500 (`expected <block end>, but found '<scalar>'`) while
the host sidecar was valid. The container's `/config/system.arch.yaml` was an
old inode from before the corruption repair (mtime 13:08, different md5).
Fix: replaced the three single-file mounts with one read-only directory mount
(`../:/repo:ro`, `compose/.env` masked), switched the `ARCH_FILE`,
`COMPOSE_FILE` and `VERSIONS_FILE` paths, and recreated the container.
Proven by atomically replacing the sidecar (`mv`): the container's view
changed with no recreate (94621 → 94622 → 94621 bytes restored), portal 200
throughout. `compose/verify/serving/verify-apps.sh` now checks landing / API / redaction on every
run so a stale or broken registry fails verification.

## Git and CI overview UI (DEC-DP-039)

- Added `GET /git` (HTML) and `GET /api/git` (JSON) to the Portal:
  - Forgejo repositories are read server-side from the Forgejo REST API using
    the admin credential or configured provider token; private repositories are
    included and each row links to the native Forgejo repository page.
  - Woodpecker repositories and recent pipeline runs are read server-side from
    the Woodpecker API using the local API token persisted by
    `scripts/delivery/gitci_e2e.py` in git-ignored
    `.cache/gitci/woodpecker.env`; each repo/pipeline links to the native
    Woodpecker UI.
  - Tokens/passwords are never included in HTML or JSON responses and never
    rendered; missing credentials/outages return `reachable: false` with a
    short error and still show native links.
- Landing page adds **Git and CI overview** plus **Forgejo repositories** and
  **Woodpecker pipelines** navigation cards.
- Live verification on 2026-12-21: `/api/git` returned Forgejo repo
  `gitci-admin/demo-project`, Woodpecker repo `gitci-admin/demo-project`, and
  5 pipelines (latest `#39 success`, branch `main`); `/git` returned HTTP 200
  with repo/pipeline tables; secret-leak assertion clean.
