# Portal technology icons

- Brand marks: [Simple Icons](https://simpleicons.org) (CC0 1.0), vendored so
  the portal has no runtime CDN dependency. Files keep their original
  `viewBox`, title and brand fill.
- Additional Simple Icons brand marks: `trino`, `forgejo`, `portainer`.
- Custom glyphs (drawn for this repository): `iceberg`, `dagster`, `kyuubi`,
  `unitycatalog`, `ossie`, `agents`, `portal`, `docs`, `cube`, `platform`,
  `openlineage`, `webapp`, `woodpecker`, `keyvault`, `deployment`.
  They use the dark slate stroke `#0f172a` and sit on a light chip in the UI.
- `minio.svg` represents the Silo (MinIO fork) lakehouse.
- Mapping lives in `src/alembic_platform/serving/portal/app.py` (`ICON_BY_ID` + keyword fallback).
  Known containers map explicitly to technology-specific icons; the Alembic
  platform logo (`/static/alembic-logo.png`, shared with the docs site and
  control-plane brand) is used in the header/favicon and as the fallback for
  genuinely unknown technologies only.
