# Local Parquet files

DBCode's Parquet support opens individual `.parquet` files and queries them
with DuckDB. On the reference laptop, Iceberg data files are plain Parquet
files under the bind-mounted `data/lakehouse/` tree.

!!! warning "This bypasses the catalog"
    A Parquet file is one data file, not a table snapshot. Reading it directly
    ignores Iceberg manifests, snapshot isolation, partition pruning and
    governance. Use [Kyuubi](kyuubi.md) for governed queries.

## Find a file

From the repository root:

```bash
find data/lakehouse -name '*.parquet' | head -20
```

The BI export is the easiest file to open:

```text
data/lakehouse/lakehouse/platform/exports/trips_by_vendor/data/*.parquet
```

Managed tables are stored under catalog-specific paths, often with UUID
directory names:

```text
data/lakehouse/lakehouse/platform/__unitystorage/catalogs/<catalog-id>/tables/<table-id>/data/*.parquet
```

## Open in DBCode

1. Open the DBCode panel.
2. Add a **Parquet** connection or open the file directly.
3. Select a `.parquet` file from the tree.
4. Use the data grid or SQL editor to inspect it.

## What you can and cannot conclude

| You can | You cannot |
| :--- | :--- |
| Inspect the schema and sample rows of one file | Know which snapshot the file belongs to |
| Check file metadata and compression | Query the table as of a transaction time |
| Confirm data was written | Assume the file is the complete table |

For snapshot-aware and valid-time queries, use the bi-temporal serving API
described in
[DEC-DP-021](../../decisions.md#dec-dp-021-bi-temporal-serving-view-valid-time-vs-transaction-time)
or the [query cookbook](../cookbook.md).

## Cleanup

Do not delete or move Parquet files to tidy the directory. Iceberg metadata
references them; removing a file breaks the table. Use the platform's Iceberg
maintenance job for cleanup.
