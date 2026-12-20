# Unity Catalog PostgreSQL metastore

Unity Catalog persists catalog metadata — catalogs, schemas, tables,
credentials bindings and grants — in a PostgreSQL database. Connecting to it
directly is useful for **read-only inspection** when the catalog API does not
expose the detail you need.

!!! danger "Metadata, not the data plane"
    This is the catalog's own database. It is not where Iceberg table data
    lives, and it is not a supported write surface. A direct write can corrupt
    catalog invariants. Use it read-only.

## Connect

| Field | Value |
| :--- | :--- |
| DBCode type | PostgreSQL |
| Host | `127.0.0.1` |
| Port | `5432` |
| Database | `unitycatalog` |
| User | value of `UCDB_USER` in `compose/.env` |
| Password | value of `UCDB_PASSWORD` in `compose/.env` |
| SSL | Off (reference phase) |

`.env.example` uses the placeholders `uc` and `change-me-ucdb`. Read the real
values from your git-ignored `compose/.env`; never paste them into a document
or a commit.

## Make the session read-only

Run this as the first statement in the session:

```sql
SET default_transaction_read_only = on;
```

DBCode may open more than one connection. Set the same option in each new
session, or use a read-only account if you create one for your environment.

## Useful inspection queries

```sql
SELECT current_database(), current_user, version();
```

```sql
SELECT table_schema, table_name
FROM information_schema.tables
WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name;
```

```sql
SELECT table_schema, table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name, ordinal_position;
```

Use the [Unity Catalog component view](../../../architecture/L3-uc.md) for the
supported catalog surface, and the catalog REST API for lifecycle operations.
The direct database is for inspection and recovery diagnostics only.

## Why it is exposed

The metastore is bind-mounted and backed up as part of the platform's durable
state. Exposing `127.0.0.1:5432` lets an operator inspect that state with the
same client used for the data sources. It does not make PostgreSQL part of the
public data surface.

## Troubleshooting

- **Password authentication failed** — check `UCDB_USER` and `UCDB_PASSWORD`
  in the `.env` file used by compose.
- **Database does not exist** — the database name is `unitycatalog` by
  default; it is set by `UCDB_NAME`.
- **Connection refused** — the `ucdb` service is in the default core profile;
  start it with `docker compose up -d ucdb`.
- **I can see tables but not data** — correct. Table data is in the lakehouse,
  addressed through the Iceberg catalog.
