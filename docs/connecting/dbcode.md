# DBCode setup

DBCode is a database IDE extension for VS Code and compatible editors. It is
the documented direct-access client for the platform's data sources.

## Install

1. Open the extensions view in your editor.
2. Search for **DBCode** and install it (or use the
   [VS Code Marketplace listing](https://marketplace.visualstudio.com/items?itemName=DBCode.dbcode)).
3. Open the DBCode panel and choose **Add Connection**.

## Add connections

The platform exposes three connection families. Start with Kyuubi; add the
others only when you need them.

| Connection   | Type         | Endpoint          | Authentication                                             |
| :----------- | :----------- | :---------------- | :--------------------------------------------------------- |
| Kyuubi       | Apache Hive  | `127.0.0.1:10009` | **Plain** (SASL/PLAIN); user `anonymous`, no password      |
| UC metastore | PostgreSQL   | `127.0.0.1:5432`  | `UCDB_USER` / `UCDB_PASSWORD`                              |
| Kafka        | Apache Kafka | `127.0.0.1:9094`  | None                                                       |
| Parquet      | Parquet file | `data/lakehouse/dbcode/` | None; run `bash compose/init/storage/download-parquet.sh` first |

Full recipes:

- [Kyuubi SQL gateway](../domains/compute/guides/kyuubi.md)
- [Unity Catalog PostgreSQL metastore](../domains/catalog/guides/uc-postgres.md)
- [Kafka](../domains/streaming/guides/kafka.md)
- [Local Parquet files](../domains/storage/guides/parquet.md)

Verify the host ports and authentication paths with:

```bash
bash compose/verify/access/verify-dbcode.sh
```

The script exercises the same drivers from the host; the DBCode UI itself is
a manual check.

## Recommended connection settings

### Kyuubi

| Field | Value |
| :--- | :--- |
| Database type | Apache Hive |
| Host | `127.0.0.1` |
| Port | `10009` |
| Database | Leave empty (recommended); the SQL examples use fully qualified names |
| Authentication | **Plain** (SASL/PLAIN) |
| Username | `anonymous` |
| Password | Leave empty |
| Protocol version | V10; fall back to V7 if the client rejects the handshake |
| Transport | TCP (binary) |

!!! warning "Do not choose None for Kyuubi"
    Kyuubi 1.9 defaults to `kyuubi.authentication=NONE`, which uses SASL/PLAIN.
    DBCode's **None** option speaks NOSASL and fails with
    `TSaslNegotiationException: Invalid status -128`. Choose **Plain** with
    user `anonymous` and an empty password.

### UC metastore

| Field | Value |
| :--- | :--- |
| Database type | PostgreSQL |
| Host | `127.0.0.1` |
| Port | `5432` |
| Database | `unitycatalog` |
| User | value of `UCDB_USER` |
| Password | value of `UCDB_PASSWORD` |
| SSL | Off |

### Kafka

| Field | Value |
| :--- | :--- |
| Database type | Apache Kafka |
| Bootstrap broker | `127.0.0.1:9094` |
| Authentication | No Auth |
| TLS | Off |

## Read-only discipline

DBCode can write to every one of these systems. For this reference platform:

- Use **SELECT** on Kyuubi. Avoid `INSERT`, `UPDATE`, `DELETE`, `DROP` and
  `ALTER` unless you are deliberately changing the platform state.
- Treat the Unity Catalog PostgreSQL metastore as **read-only**. A direct write
  bypasses catalog invariants and can corrupt the catalog.
- Kafka producing is allowed for test messages, but it feeds real pipelines.
- Parquet downloads are local copies; do not edit files under the lakehouse
  bucket tree.

The platform does not yet enforce a read-only principal on these connections.
That is a documented limitation, not a permission model.

## DBCode's AI features and the platform MCP

DBCode has its own AI and MCP integrations. Those are separate from the
platform's [documentation MCP](../domains/docs/guides/mcp.md): the documentation MCP is a
read-only knowledge server about the platform, while DBCode's AI works on the
database connections you configure.

If you connect an agent to both, give the agent the documentation MCP first
for platform context, then let it use DBCode or Kyuubi for queries under your
own permissions.

## Troubleshooting

See [Troubleshooting](../start/troubleshooting.md) for connection refused, Hive
protocol, Kafka metadata and authentication errors.
