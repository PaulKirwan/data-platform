# Portainer container management UI

- date: 2026-12-19
- status: local reference service added to the `apps` profile
- model: `SYS-DATA-PLATFORM.CNT-PORTAINER`,
  `CNT-PORTAINER.CMP-CONSOLE`, `REL-ENG-PORTAINER-01`
- related: [`../user/getting-started.md`](../start/getting-started.md),
  `compose/README.md`

## Purpose

The platform is a Docker Compose stack with many long-running services and
one-shot init containers. Portainer CE provides a loopback-only web console for
operators to inspect containers, images, volumes and stacks, read logs and
start/stop/restart services without remembering every compose profile. It is a
convenience and troubleshooting surface: it is not part of the data path and no
platform service depends on it.

## Architecture and trust boundary

```text
operator browser
      │  HTTPS (loopback) 127.0.0.1:9443  /  HTTP 127.0.0.1:9002
      ▼
CNT-PORTAINER.CMP-CONSOLE  (Portainer CE 2.45.6)
      │  Docker Engine API through the mounted /var/run/docker.sock
      ▼
Docker Engine (host) ── all data-platform containers and stacks
```

- **D4 model:** `CNT-PORTAINER` is a `ui` container with one `service`
  component, `CMP-CONSOLE`. `REL-ENG-PORTAINER-01` records the operator →
  console relationship. The Docker Engine is the host runtime and is not
  modelled as a D4 node, so the socket access is described in the container
  and component descriptions.
- **Loopback only:** both host ports bind to `127.0.0.1`
  (`9002` → container HTTP `9000`, `9443` → container HTTPS `9443`).
  Portainer's own edge/tunnel port (`8000`) is not published.
- **Docker socket:** the container mounts `/var/run/docker.sock`, which is
  root-equivalent access to the host Docker daemon. This is deliberate for a
  local management console; do not expose the port beyond loopback.
- **Durable state:** `/data` binds to the repo-top-level `data/portainer/`
  directory (DEC-DP-009). It holds the Portainer database with the admin
  account, settings and endpoint configuration; it is git-ignored.

## Configuration (reference compose)

| Variable | Purpose |
| :--- | :--- |
| `PORTAINER_ADMIN_PASSWORD_HASH` | Bcrypt hash passed to `--admin-password` on first initialization. The example value is the hash of `admin` for the local reference; regenerate with `python3 -c 'import bcrypt; print(bcrypt.hashpw(b"new-password", bcrypt.gensalt()).decode())'`. |

The compose service is `portainer` (`portainer/portainer-ce:2.45.6`) in the
`apps` profile; it runs with
`--admin-password <hash> --host unix:///var/run/docker.sock`.
`.env.example` carries the reference hash; `.env` is git-ignored. The hash
(and therefore the password) only applies when `data/portainer/` is empty:
Portainer ignores `--admin-password` after the admin account exists.

## Credentials

The local reference uses **admin / Portainer-12** (12 characters). This is a
deliberately weak, local-only credential for a loopback-bound console with
Docker socket access. Change it in the Portainer UI (or reset
`data/portainer/` and set a new hash) before using the console on any shared or
networked host.

## Verification

```bash
cd compose
docker compose config --quiet
docker compose up -d portainer
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:9002/api/system/status
curl -ks -o /dev/null -w '%{http_code}\n' https://127.0.0.1:9443/
curl -fsS -X POST http://127.0.0.1:9002/api/auth \
  -H 'Content-Type: application/json' \
  -d '{"Username":"admin","Password":"Portainer-12"}'
```

Observed on 2026-12-19: compose config valid; HTTP status `200`; HTTPS UI
`200`; the auth call returns a JWT for `admin`. The admin password was then
rotated to the 12-character reference with `PUT /api/users/1/passwd` (`204`);
the new credential authenticates and the previous one is rejected (`422`). No
healthcheck is declared in compose: the Portainer image is a static Go binary
with no shell or HTTP client, so an in-container probe cannot be expressed
reliably; the external checks above are the verification.

### First login / local environment

Portainer does not create the local Docker environment automatically when the
admin account is pre-seeded with `--admin-password`. On a fresh
`data/portainer/`, add it once after login (UI: *Add environment → Docker →
local socket*, or with the JWT from `/api/auth`):

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -F "Name=local" -F "EndpointCreationType=1" -F "ContainerEngine=docker" \
  http://127.0.0.1:9002/api/endpoints
```

After that, the console lists every container (verified: 83 containers visible
through the mounted socket in the reference stack).

## Caveats

- Portainer is a management UI, not a hardened gateway: it holds the Docker
  socket and its admin account is the weakest link in the local stack.
- The admin password is set only on first initialization. Rotate it in the UI
  or recreate `data/portainer/` deliberately.
- The local environment registration lives in `data/portainer/`; removing that
  directory resets both the admin account and the environment.
- Portainer's own telemetry/analytics is unrelated to the platform telemetry
  pipeline; the service does not emit OTLP.
