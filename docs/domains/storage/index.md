# Storage & Lakehouse

The lakehouse uses S3-compatible Silo object storage (`127.0.0.1:9000`, console
`127.0.0.1:9001`), Apache Iceberg tables and Unity Catalog as the metadata and
credential-vending surface. Durable state lives under `data/lakehouse/` on the
host (git-ignored).

## Guides

- [Local Parquet files](guides/parquet.md) — download a governed export with
  `compose/init/storage/download-parquet.sh` and inspect it with DBCode/DuckDB.
- [Connection matrix](../../connecting/index.md) — all access paths.

## Operations and verification

- Foundation verification: `compose/verify/storage/verify-foundation.sh`
  checks catalog persistence, S3 write/read and Spark/Iceberg REST access.
- Lakehouse maintenance, exports and reconcile jobs live under
  `src/alembic_platform/compute/pipelines/` and are scheduled through Dagster.

## Architecture

- [Unity Catalog view](../../architecture/L3-uc.md)
- [Data-plane container view](../../architecture/L2-data.md)
- [Platform overview](../../start/platform-overview.md)
