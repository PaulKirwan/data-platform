# DBCode connectivity verification

- date: 2026-12-12
- scope: DBCode recipes for Kyuubi, the UC PostgreSQL metastore, Kafka and
  local Parquet
- result: **partial — Kafka listener and Kyuubi SASL transport verified;
  DBCode GUI and the remaining sources pending**

## Verified in this repository

| Check | Command | Result |
| :--- | :--- | :--- |
| Kafka host listener is published and advertises `127.0.0.1:9094` | `docker run --rm --network host apache/kafka:3.9.0 /opt/kafka/bin/kafka-broker-api-versions.sh --bootstrap-server 127.0.0.1:9094` | PASS — broker `127.0.0.1:9094`, Produce/Fetch/Metadata usable |
| Kyuubi accepts SASL/PLAIN | `beeline -u "jdbc:hive2://127.0.0.1:10009/;user=anonymous" -e "SELECT 1"` | PASS |
| Kyuubi accepts explicit `auth=PLAIN` | `beeline -u "jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=PLAIN" -e "SELECT 1"` | PASS |
| Kyuubi rejects NOSASL | `beeline -u "jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=noSasl" -e "SELECT 1"` | Expected failure: `Invalid status -128` |
| Docs and MCP images build | `bash compose/verify-docs.sh` | PASS |
| Connection recipes are in the docs and MCP index | `curl http://127.0.0.1:8087/health` / `get_connection_recipe` | PASS |

## Why the Kyuubi error happens

Kyuubi's default `kyuubi.authentication=NONE` is a **SASL/PLAIN** listener with
no credential check. DBCode's **None** authentication option uses NOSASL and
does not send the SASL handshake, so the server reports:

```text
TSaslNegotiationException: Invalid status -128
```

The fix is DBCode **Plain**, user `anonymous`, blank password. Do not switch
Kyuubi to NOSASL: the platform's verified beeline URLs use the SASL transport.
This is recorded in the DEC-DP-023 amendment.

## Pending full-stack checks

| Check | Command | Status |
| :--- | :--- | :--- |
| Kyuubi HiveServer2 port from host | `nc -z 127.0.0.1 10009` | PASS |
| UC PostgreSQL port | `nc -z 127.0.0.1 5432` | PASS |
| Parquet files exist | `find data/lakehouse -name '*.parquet' \| head` | PASS |
| DBCode Kyuubi query | DBCode → Apache Hive, `127.0.0.1:10009`, **Plain**, user `anonymous` | manual |
| DBCode PostgreSQL browse | DBCode → PostgreSQL, `127.0.0.1:5432`, `unitycatalog` | manual |
| DBCode Kafka browse | DBCode → Apache Kafka, `127.0.0.1:9094` | manual |
| DBCode Parquet open | Open the export Parquet file | manual |

## Why 9094

The in-network advertised listener is `kafka:9092`; a host client cannot
resolve that name after metadata discovery. The compose reference adds an
`EXTERNAL` listener advertised at `127.0.0.1:9094` and publishes it. Internal
services remain on `kafka:9092`. This is the only platform change required for
DBCode's Kafka path (DEC-DP-023).

## Reproduce the Kafka check

```bash
cd compose
docker compose up -d kafka
docker run --rm --network host apache/kafka:3.9.0 \
  /opt/kafka/bin/kafka-broker-api-versions.sh --bootstrap-server 127.0.0.1:9094
```

Expected: the first line reports `127.0.0.1:9094 (id: 1 rack: null)`.

## Manual DBCode checks

1. **Kyuubi** — Apache Hive driver, `127.0.0.1:10009`, no auth, user
   `anonymous`, protocol V10. `SHOW DATABASES;` then
   `SELECT COUNT(*) FROM unity.bronze.trips;`.
2. **UC metastore** — PostgreSQL, `127.0.0.1:5432`, database `unitycatalog`,
   `UCDB_USER`/`UCDB_PASSWORD` from `compose/.env`. Set
   `default_transaction_read_only = on` before browsing.
3. **Kafka** — Apache Kafka, `127.0.0.1:9094`, no auth. List topics and open
   `trips.raw`.
4. **Parquet** — open a file under
   `data/lakehouse/lakehouse/platform/exports/trips_by_vendor/data/`.

Record the DBCode version and any protocol fallback (V7) when the stack is
running.
