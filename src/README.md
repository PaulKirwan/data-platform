# Source

All executable platform code lives under `src/alembic_platform/`, organized by
logical platform domain:

- `core/` — shared authz, telemetry producer and traceability helpers
- `storage/`, `streaming/`, `compute/`, `catalog/`, `governance/`,
  `semantics/`, `analytics/`, `serving/`, `observability/`, `agents/`,
  `deployment/`, `operations/`, `docs/`

Tests mirror the domains under `tests/<domain>/`. Domain configs live under
`config/<domain>/`, contracts under `contracts/<domain>/`, infrastructure under
`iac/<domain>/`, and domain verification scripts under `compose/{init,verify}/`.

Annotate active components and flows so the D4 linter can verify traceability
— see `skills/d4/SKILL.md` for the exact annotation syntax:

- components carry `@arch-id` with their component ID
- flows carry `@arch-rel` with their relationship ID

`planned` and `deprecated` components and flows are exempt.
