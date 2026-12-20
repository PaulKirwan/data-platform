# DBCode connectivity verification

- date: 2026-12-12
- scope: DBCode recipes for Kyuubi, the UC PostgreSQL metastore, Kafka and
  downloaded Parquet exports
- result: **PASS at the protocol level** (`bash compose/verify/access/verify-dbcode.sh` →
  **5 passed, 0 failed**) — the exact host ports, drivers and authentication
  modes documented for DBCode were exercised with native clients. The DBCode
  GUI itself was not available in this environment, so the extension UI
  remains a manual client check.

## Verified

| Check | Command | Result |
| :--- | :--- | :--- |
| Kyuubi host listener | `beeline -u "jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=PLAIN" -e "SELECT COUNT(*) FROM unity.lambda.trips"` | PASS — 3,292 rows |
| Kyuubi NOSASL rejection | same URL with `auth=noSasl` | Expected failure; Kyuubi logs `TSaslNegotiationException: Invalid status -128` |
| UC PostgreSQL host listener | `psql -h 127.0.0.1 -p 5432 ... -c "SET default_transaction_read_only=on; SELECT ..."` | PASS — 18 metadata tables |
| Kafka host listener | `kafka-topics.sh --bootstrap-server 127.0.0.1:9094 --list` | PASS — `trips.raw`, `trips.processed`, `trips.dlq`, `alerts`, telemetry topics |
| Parquet download | `bash compose/init/storage/download-parquet.sh` | PASS — valid `PAR1` file under `data/lakehouse/dbcode/` |
| Parquet read | `pyarrow.parquet.read_table(downloaded)` | PASS — 3 rows, columns `vendor_id`, `trips`, `revenue`, `avg_distance` |
| DBCode driver/settings | recipes in `docs/connecting/` | PASS — Hive/PostgreSQL/Kafka/Parquet drivers documented |

All connections used the loopback host ports that DBCode uses, not Docker
service names. The Kyuubi and PostgreSQL checks ran from a host-network client
container so the `127.0.0.1` paths were exercised exactly.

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

## Parquet: the bind mount is not a Parquet file

Silo is S3-compatible, but its on-disk layout is not. A key such as:

```text
data/lakehouse/lakehouse/platform/exports/trips_by_vendor/data/00000-0-....parquet
```

is a **directory** containing `xl.meta` and erasure-coded `part.1` blocks, not
a Parquet file. DBCode cannot open it directly. `compose/init/storage/download-parquet.sh`
streams the object through the S3 API into `data/lakehouse/dbcode/`, outside
the bucket tree, where DBCode's Parquet driver can read it:

```bash
bash compose/init/storage/download-parquet.sh
# PARQUET-OK file=.../data/lakehouse/dbcode/00000-0-....parquet bytes=1807
```

The downloaded file is a point-in-time copy, not an Iceberg snapshot.

## Manual DBCode GUI check

1. **Kyuubi** — Apache Hive driver, `127.0.0.1:10009`, **Plain**, user
   `anonymous`, blank password, protocol V10. Run `SHOW DATABASES;` and
   `SELECT COUNT(*) FROM unity.lambda.trips;`. Fall back to V7 only if the
   handshake fails.
2. **UC metastore** — PostgreSQL, `127.0.0.1:5432`, database `unitycatalog`,
   `UCDB_USER`/`UCDB_PASSWORD` from `compose/.env`. Set
   `default_transaction_read_only = on` before browsing.
3. **Kafka** — Apache Kafka, `127.0.0.1:9094`, no auth. List topics and open
   `trips.raw`.
4. **Parquet** — run `bash compose/init/storage/download-parquet.sh`, then open the file
   under `data/lakehouse/dbcode/` with the Parquet driver.

Record the DBCode version and any protocol fallback when the GUI is exercised.
The protocol paths above are the ones DBCode uses.
