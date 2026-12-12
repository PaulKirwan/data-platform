# Governance readiness: Dex OIDC and the UC authorization gate

- date: 2026-12-12
- Dex: `dexidp/dex:v2.46.1-alpine` (optional `governance` profile)
- Unity Catalog: OSS 0.7.0, authorization **disabled** on the reference stack
- Verification: `bash compose/verify-idp.sh` → **5 passed, 0 failed**

## What is ready

Dex runs as `CNT-IDP` in the `governance` profile on
`127.0.0.1:5556`. It advertises a local issuer (`http://dex:5556`), supports
the `client_credentials` grant and issues audienced service tokens for the
`unitycatalog` and `platform-services` clients. The mock callback connector is
for governance tests only; the reference phase is service-identity oriented
(DEC-DP-014).

The UC entrypoint now renders the OIDC properties from environment variables:

| Property | Default |
| :--- | :--- |
| `server.authorization` | `disable` (`UC_AUTHORIZATION`) |
| `server.authorization-url` | `http://dex:5556/auth` (`DEX_ISSUER`) |
| `server.token-url` | `http://dex:5556/token` (`DEX_ISSUER`) |
| `server.client-id` | `unitycatalog` (`UC_SERVER_CLIENT_ID`) |
| `server.allowed-issuers` | `http://dex:5556` (`DEX_ISSUER`) |
| `server.audiences` | `*` (service tokens have per-client audiences) |

`verify-idp.sh` confirms Dex discovery, the client-credentials grant, the
issued token audience and that UC authorization is still gated off.

## Why authorization is not enabled yet

Flipping `UC_AUTHORIZATION=enable` makes UC accept only tokens it issued and
enforces grants on every request. Every client must then be migrated in the
same change:

| Client | Current token | Required migration |
| :--- | :--- | :--- |
| Spark pipelines / Spark Connect / Livy | `token=not-used` | OAuth provider with `exchangeForUcToken=true`, per-service client ID/secret, UC user with matching `externalId` |
| Kyuubi (Spark 3.5) | `token=not-used` | same OAuth config in `spark-defaults.conf` |
| PyIceberg (exports, DLQ, serving) | `token=not-used` | fetch/exchange a UC token at startup and pass it as `token` |
| Trino Iceberg REST | static lakehouse keys | OAuth2 client credentials + UC token exchange, or short-lived token injection |
| Flink Iceberg REST | static lakehouse keys | same OAuth migration |
| Agents / notebooks | static front-door | inherit the front-door service identity |
| DBCode / Kyuubi users | anonymous | per-person or per-service UC user with grants |

Enabling without that migration returns `401 UNAUTHENTICATED` on the catalog,
Spark, PyIceberg, Trino and Cube paths. The verified stack would break, which
DEC-DP-018 explicitly forbids.

## Enablement checklist

1. Create one Dex static client and one UC user (`externalId` = client ID) per
   service.
2. Grant `USE CATALOG`, `USE SCHEMA` and `SELECT`/`MODIFY` on the governed
   objects to each service user; keep admin only for bootstrap.
3. Migrate Spark clients to `auth.type=oauth` with
   `oauth.exchangeForUcToken=true`.
4. Add a token helper for PyIceberg/Trino/Flink that exchanges the Dex token at
   `/api/1.0/unity-control/auth/tokens` and refreshes before expiry.
5. Set `UC_AUTHORIZATION=enable`, recreate UC, and run the full verification
   suite (`verify-foundation`, `verify-apps`, `verify-cube-metabase`,
   `verify-dbcode`, `verify-registry`).
6. Keep the admin token out of source; rotate it after provisioning.

Until steps 1–5 land, keep `UC_AUTHORIZATION=disable` and the loopback-only
network boundary.

## Commands

```bash
cd compose
docker compose --profile governance up -d dex
bash verify-idp.sh
```
