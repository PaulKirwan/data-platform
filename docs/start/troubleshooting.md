# Troubleshooting

## Connection refused

| Symptom | Likely cause | Fix |
| :--- | :--- | :--- |
| `127.0.0.1:10009` refused | Kyuubi is not running (compute profile) | `docker compose --profile compute up -d kyuubi` |
| `127.0.0.1:9094` refused | Kafka docs listener not up or broker not healthy | `docker compose up -d kafka`; check `docker compose ps` |
| `127.0.0.1:5432` refused | PostgreSQL metastore not running | `docker compose up -d ucdb` |
| `127.0.0.1:8086` refused | Docs site not running (apps profile) | `docker compose --profile apps --profile compute up -d docs` |
| `127.0.0.1:8087` refused | Docs MCP not running | `docker compose --profile apps --profile compute up -d docs-mcp` |
| `127.0.0.1:13003` refused | Marquez web not running | `docker compose --profile apps --profile compute up -d marquez-db marquez marquez-web` |
| `127.0.0.1:54321` refused | Supabase gateway not running | `docker compose --profile apps --profile compute up -d supabase-db supabase-gateway` |
| `127.0.0.1:13005` refused | BaaS web app not running | `docker compose --profile apps --profile compute up -d webapp` |

## Supabase gateway returns 401 or wrong API key

The Envoy gateway expects `apikey` and `Authorization: Bearer` headers from
`compose/.env` (`SUPABASE_ANON_KEY` for clients, `SUPABASE_SERVICE_ROLE_KEY`
only server-side). Studio at the gateway root uses HTTP basic auth
(`SUPABASE_DASHBOARD_USERNAME` / `SUPABASE_DASHBOARD_PASSWORD`). If Supavisor
says `no tenant identifier provided`, use a tenant-suffixed user such as
`postgres.data-platform`.

All published ports are bound to `127.0.0.1`. If you are on a remote machine,
forward the port over SSH rather than changing the bind address.

## Kafka connects but metadata fails

Use `127.0.0.1:9094`, not `9092`. The broker advertises `kafka:9092` to
in-network clients; that hostname does not resolve from your laptop. See
[Kafka](../domains/streaming/guides/kafka.md).

## Kyuubi handshake or protocol error

DBCode's Apache Hive driver supports protocol V7 and V10. Start with V10; if
the handshake fails, switch to V7. Also verify you selected **Apache Hive**,
not PostgreSQL or Spark Thrift.

An `Invalid status -128` or `TSaslNegotiationException` is an authentication
transport mismatch, not a protocol-version problem. Kyuubi uses SASL/PLAIN by
default; DBCode's **None** option uses NOSASL and is rejected. Choose
**Plain**, user `anonymous`, blank password. In a JDBC URL, keep the default
SASL transport (or use `auth=PLAIN`) and remove `auth=noSasl`.

Verified against the running Kyuubi:

```text
jdbc:hive2://127.0.0.1:10009/;user=anonymous            # works
jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=PLAIN # works
jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=noSasl # Invalid status -128
```

## First Kyuubi query times out

Kyuubi starts a Spark engine on demand. The first query can take 30–90 seconds
on a laptop. Retry once after the Kyuubi container log reports the engine is
ready:

```bash
docker compose logs -f kyuubi
```

## Unity Catalog password fails

Read `UCDB_USER` and `UCDB_PASSWORD` from the same `compose/.env` file compose
uses. The values in `.env.example` are placeholders; if you changed them,
update your DBCode connection. The database name is `unitycatalog` by default.

## I can see catalog tables but not data

The PostgreSQL metastore contains metadata, not table data. Use
[Kyuubi](../domains/compute/guides/kyuubi.md) for table data, or the
[bi-temporal serving API](../domains/compute/guides/cookbook.md#bi-temporal-http-queries) for snapshot
queries.

## Table not found in Kyuubi

Qualify the name as `unity.<namespace>.<table>`. For example:

```sql
SELECT COUNT(*) FROM unity.lambda.trips;
```

Use `SHOW DATABASES;` and `SHOW TABLES IN unity.<namespace>;` to confirm the
namespace is populated.

## A query returns unexpected nulls

Spark's JSON reader nulls malformed fields rather than failing the job. Check
the source topic and the quarantine table:

```sql
SELECT COUNT(*) FROM unity.quarantine.trips;
```

Flink has different DQ semantics; the three-way reconciliation ratios are not
a like-for-like correctness score. Read
[DEC-DP-010](../decisions.md#dec-dp-010-controlled-lambdakappa-comparison-and-log-retention).

## The docs site shows a 404

The site uses directory URLs. Use the trailing slash:

- <http://127.0.0.1:8086/user/>
- <http://127.0.0.1:8086/architecture/>

If an old bookmark fails, navigate from the home page. The site is rebuilt from
the repository; stale content means the image was not rebuilt.

## The MCP returns stale or empty answers

```bash
curl -s http://127.0.0.1:8087/health | jq
docker compose logs --tail=100 docs-mcp
```

Rebuild after documentation changes:

```bash
cd compose
docker compose --profile apps --profile compute build docs-mcp
docker compose --profile apps --profile compute up -d docs-mcp
```

If the health endpoint reports zero documents, the index build failed; rebuild
and inspect the build log.

## An agent claims a capability that does not exist

Ask it to call `platform_overview` or `get_architecture_entity` and check the
status. The documentation MCP reports `active` versus `planned`; the
architecture pages show the same statuses. All modelled tickets are closed;
the experimental Kyuubi Flink SQL front remains documented with its upstream
Flink 1.19 vs cluster 1.20 version limitation rather than advertised as the
production kappa path.

## Still stuck

- Re-run the relevant verification script in `compose/`.
- Read the [architecture views](../architecture/overview.md) for the component
  and its relationships.
- Read the [decision log](../decisions.md) for the rationale and known
  limitations.
