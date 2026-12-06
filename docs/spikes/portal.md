# Platform Portal verification (DEC-DP-020)

- date: 2026-12-06
- service: `portal` (compose profile `apps`), `http://127.0.0.1:8005`

## Verified

| Check | Result |
| :--- | :--- |
| Landing page renders the system overview (name, description, counts, standards) | ✓ |
| Navigation cards: Grafana, Jupyter, Silo console, Serving/Semantic/Ontology API docs, Livy, UC REST | ✓ |
| Container table with live status from the sidecar | ✓ |
| `/api/config`: 19 compose services with image, profiles, ports, env **keys only** | ✓ |
| Secret redaction: no `.env` values present in any response | ✓ |
| `/api/versions`: 18 rows parsed from the pinned matrix | ✓ |
| Sidecar metadata joined to compose via `ArchID` comments | ✓ |
| `/api/overview` JSON for tooling | ✓ |

## Design notes

- Read-only by construction: no Docker socket, no write endpoints. The
  control plane (`CMP-CONTROL`) remains planned and gated by the IdP/RBAC
  phase (DEC-DP-018/020).
- Configuration is always in sync: the portal reads `system.arch.yaml`,
  `compose/docker-compose.yml` and `docs/versions.md` from read-only mounts.
- Environment values are never returned; only keys. A regression assert in
  the verification greps for known secret values.
