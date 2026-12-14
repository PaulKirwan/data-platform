# Governance: Dex OIDC and enforced Unity Catalog authorization

- date: 2026-12-13
- Dex: `dexidp/dex:v2.46.1-alpine` (core service)
- Unity Catalog: OSS 0.7.0, **authorization enabled**
- Verification: `bash compose/verify-idp.sh` → **7 passed, 0 failed**
- Full stack: foundation **7/7**, workloads **10/10**, apps **45/45**,
  Cube/Metabase **7/7**, DBCode **5/5**, orchestration **4/4**

## What is enabled

UC now enforces privileges on every request. Anonymous catalog access returns
`401 UNAUTHENTICATED`; a valid UC token is required.

Dex issues client-credentials service tokens. The flow is:

```text
Dex /token (client_credentials)
  → UC /api/1.0/unity-control/auth/tokens (RFC 8693 exchange)
  → UC-issued access token
  → UC REST / Iceberg REST / catalog clients
```

Three service identities are provisioned:

| Dex client | UC user name | UC grants |
| :--- | :--- | :--- |
| `svc-platform` | Svc Platform | `USE CATALOG`, `SELECT`, `MODIFY`, `CREATE SCHEMA`; `USE SCHEMA`, `CREATE TABLE`, `SELECT`, `MODIFY` on every platform schema; table-level `SELECT`/`MODIFY` on existing tables |
| `svc-serving` | Svc Serving | `USE CATALOG`, `SELECT`; per-schema `USE SCHEMA`, `SELECT`; table-level `SELECT` |
| `svc-agents` | Svc Agents | `USE CATALOG`, `SELECT`; per-schema `USE SCHEMA`, `SELECT`; table-level `SELECT` |

`compose/provision-uc-authz.sh` is idempotent. It obtains each Dex subject,
creates/keeps the UC user, and applies the grants through the UC CLI with the
bootstrap admin token from `etc/conf/token.txt`.

## Client migration

`apps/pipelines/uc_auth.py` exchanges Dex tokens for UC tokens and caches them.
`compose` runs `uc-token-init`, which writes:

```text
data/uc-tokens/platform.token
data/uc-tokens/serving.token
data/uc-tokens/agents.token
```

- Spark pipelines, Spark Connect, Kyuubi, Livy and Flink consume
  `platform.token`.
- Serving, semantic API and ontology use `serving.token`.
- Agent tools and monitor use `agents.token`.
- Trino uses `serving.token` as `iceberg.rest-catalog.oauth2.token`.
- PyIceberg clients read the token file through `uc_auth.uc_token()`.
- Dagster overrides `UC_TOKEN_FILE=/tokens/platform.token` for the export job,
  because the export publisher writes through the serving container.

The UC token-signing key is persisted with the rest of UC's config at
`data/uc/conf/`. Tokens remain valid across UC restarts, which the foundation
drill exercises.

## Findings from the migration

1. **Dex client-credentials tokens have no `azp`/`client_id` claim.** UC 0.7
   resolves service exchange tokens by `email` fallback to the opaque Dex
   `sub`. The service UC users therefore use `email=<dex-sub>` and
   `externalId=<client-id>`. The provisioning script derives the subject from
   the token.
2. **Table metadata checks need table-level grants.** Schema/catalog `SELECT`
   was not sufficient for `GET /tables/...` in this UC build; the provisioning
   script enumerates tables and grants table-level `SELECT`/`MODIFY`.
3. **Policy is loaded at startup.** Grants made after UC starts are visible
   after a restart (or with policy refresh enabled). VM restarts during the
   migration were followed by a UC recreate.
4. **Token files are bootstrapped once.** UC tokens expire after 24 hours;
   `uc-token-init` and the clients that cached a token at startup must be
   restarted after expiry until a refresh sidecar is added.

## Verification

```bash
cd compose
bash provision-uc-authz.sh
bash verify-idp.sh
bash verify-foundation.sh
bash verify-workloads.sh
bash verify-apps.sh
bash verify-cube-metabase.sh
bash verify-dbcode.sh
bash verify-orchestration.sh
```

`verify-idp.sh` checks Dex discovery, client credentials, the UC token
exchange, the 401 anonymous path and an authenticated table read.

## Limits

- Service identities are shared by service, not per person. Per-person
  propagation remains the DEC-DP-014 upgrade path.
- No TLS in the reference phase; listeners remain loopback-only.
- The UC bootstrap admin token is still required for provisioning. It is
  stored only in the UC container/config tree and never committed.

## D4 v1.5 assurance

D4 1.5.0 adds the annotation-aware scan and the unified `assure` report. The
CI workflow runs both and uploads `build/d4/scan.json` and
`build/d4/assure.json` as the `d4-assurance` artifact.

Local result on 2026-12-14:

| Check | Result |
| :--- | :--- |
| Declared | 89 nodes / 169 relationships (88 active nodes / 132 active relationships) |
| Annotated | 88 nodes / 132 relationships; 105 test references |
| Missing / ghost | 0 / 0 |
| IaC linkage | 53 linked; 35 unlinked active elements (`D4-G054` warnings) |
| `d4 assure` | pass; 4 sections, 0 errors, 38 warnings |
| Contracts content | 4 contracts; 1 JSON Schema validated; 3 `other` contracts are reference-only (`D4-G077`) |

The 35 IaC-unlinked elements are real — mostly code-only components whose
runtime is covered by a parent container, plus services that do not yet carry
a Compose `ArchID` tag. They are warnings, not errors; tag them incrementally
or record time-bounded exceptions. `d4 contracts compat` detects a new
required property as `D4-G072` (exit `1`) when comparing the trip-event JSON
Schema, so the compatibility check covers forward-breaking producer changes.
