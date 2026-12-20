# Local Parquet files

DBCode's Parquet support opens individual `.parquet` files and queries them
with DuckDB. The platform's S3 objects are valid Parquet, but **the bind-mounted
lakehouse tree is not**. Silo stores every object in its own on-disk layout
(`xl.meta` plus part files), so a path such as
`data/lakehouse/.../00000-0-....parquet` is a directory, not a Parquet file.

Download a governed export through the S3 API, then open the downloaded copy:

```bash
bash compose/init/storage/download-parquet.sh
```

The helper streams the newest object under
`s3://lakehouse/platform/exports/trips_by_vendor/data/` to
`data/lakehouse/dbcode/` and prints the local path. The directory is
git-ignored. To fetch another prefix:

```bash
bash compose/init/storage/download-parquet.sh platform/exports/some_export/data/
```

!!! warning "This bypasses the catalog"
    The downloaded file is one object at one point in time, not a table
    snapshot. Reading it directly ignores Iceberg manifests, snapshot
    isolation, partition pruning and governance. Use [Kyuubi](../../compute/guides/kyuubi.md) for
    governed queries and snapshot-aware reads.

## Open in DBCode

1. Run `bash compose/init/storage/download-parquet.sh`.
2. Open the DBCode panel.
3. Add a **Parquet** connection or open the file directly.
4. Select the file under `data/lakehouse/dbcode/`.
5. Use the data grid or SQL editor to inspect it.

## What you can and cannot conclude

| You can | You cannot |
| :--- | :--- |
| Inspect the schema and sample rows of one exported object | Know which Iceberg snapshot the object belongs to |
| Check file metadata and compression | Query the table as of a transaction time |
| Confirm an export was written | Assume the object is the complete table |

For snapshot-aware and valid-time queries, use the bi-temporal serving API
described in
[DEC-DP-021](../../../decisions.md#dec-dp-021-bi-temporal-serving-view-valid-time-vs-transaction-time)
or the [query cookbook](../../compute/guides/cookbook.md).

## Do not edit the lakehouse tree

Do not delete, rename or edit files under `data/lakehouse/lakehouse/`.
Iceberg and Silo metadata reference them; changing the tree breaks tables and
objects. The download helper writes only to `data/lakehouse/dbcode/`, outside
the bucket. Use the platform's Iceberg maintenance job for cleanup.
