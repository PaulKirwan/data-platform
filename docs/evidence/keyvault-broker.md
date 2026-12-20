# KeyVault broker capability — OpenBao behind a provider-neutral broker API

- date: 2026-12-19
- decision: `DEC-DP-030`
- status: local reference broker API/sidecar and OpenBao 2.7.4 backend
  implemented; production hardening follow-ups recorded
- model: `SYS-DATA-PLATFORM.CNT-KEYVAULT`,
  `CNT-KEYVAULT.CMP-BROKER`, `CNT-KEYVAULT.CMP-OPENBAO`
- related: [`control-plane-integration.md`](control-plane-integration.md)

## Purpose

The platform and external control plane need a keyvault capability for Git
provider tokens, product service-principal credentials, Flowable credentials and
future adapter secrets. Applications must not embed a specific keyvault SDK or
talk directly to OpenBao/Vault/cloud secret managers: OpenBao is the first
backend behind a **provider-neutral broker API/sidecar**, so the platform can
swap to another secret manager later without changing clients.

## Architecture and trust boundary

```text
control-plane / platform services
        │  POST /v1/secrets/resolve {"reference": "secret://<path>"}
        │  OIDC bearer token + client/group + path-prefix checks
        ▼
CNT-KEYVAULT.CMP-BROKER  (FastAPI sidecar, loopback or internal network)
        │  provider adapter interface (OpenBao first; swappable)
        │  broker-only credential from env/secret store
        ▼
CNT-KEYVAULT.CMP-OPENBAO  (OpenBao 2.7.4 KV v2; internal compose network only)
```

- **Broker API contract:** `POST /v1/secrets/resolve` accepts a single
  `secret://<path>` reference and returns `{"value": "..."}` with
  `Cache-Control: no-store`. `GET /health` is public and exposes only service,
  provider name and status (no URLs or credentials).
- **Caller authorization (fail closed):** callers present OIDC bearer tokens;
  the broker validates Dex userinfo, issuer and expiry, then requires a
  configured client (`KEYVAULT_ALLOWED_CLIENTS`, default
  `svc-control-plane,svc-platform`) or group (`KEYVAULT_ALLOWED_GROUPS`) match,
  and restricts references to configured path prefixes
  (`KEYVAULT_ALLOWED_PREFIXES`, default `control-plane/`). Unknown/invalid
  tokens return 401; unauthorized callers or prefixes return 403.
- **No direct provider access:** OpenBao publishes no host port in the compose
  stack; only the broker on the internal network can reach it. Clients never
  learn provider URLs, tokens or implementation details.
- **Provider swap seam:** `src/alembic_platform/governance/keyvault_broker/provider.py` defines the
  `SecretProvider` interface and `OpenBaoProvider` (KV v2 HTTP API). The
  provider is selected by `SECRET_MANAGER_PROVIDER` (default `openbao`); a new
  keyvault backend implements the same `resolve(reference) -> str` contract and
  is selected by configuration without changing the broker routes or clients.
- **Reference convention:** `secret://<path>` maps to the backend secret path;
  OpenBao KV v2 stores a JSON object containing a single value (convention:
  `{"value": "..."}` or a one-string-field object). Provider/adapter details
  never leak into references used by clients.
- **Audit and telemetry:** resolved requests emit audit/metric events with the
  actor subject and reference/path (no secret value, no provider/broker token);
  provider errors are generic and fail closed (503). Values are never logged or
  cached by the broker.

## Configuration (reference compose)

| Variable | Purpose |
| :--- | :--- |
| `SECRET_MANAGER_PROVIDER` | Provider adapter selector (default `openbao`). |
| `OPENBAO_URL` | Internal OpenBao base URL (`http://openbao:8200` in compose). |
| `OPENBAO_KV_MOUNT` | KV v2 mount name (default `secret`). |
| `OPENBAO_TOKEN` | Broker's own credential resolved from env/secret store; never exposed to clients. Local reference uses the dev root token placeholder, production uses AppRole/periodic token. |
| `KEYVAULT_ALLOWED_CLIENTS`, `KEYVAULT_ALLOWED_GROUPS` | OIDC caller allowlist for broker authentication. |
| `KEYVAULT_ALLOWED_PREFIXES` | Secret path-prefix scoping (default `control-plane/`). |
| `DEX_USERINFO_URL`, `DEX_ISSUER` | OIDC userinfo validation endpoint/issuer. |

The compose services are `openbao` (`openbao/openbao:2.7.4`, dev mode for the
local reference; internal network only) and `keyvault-broker` (loopback
`127.0.0.1:8205`). `compose/.env.example` carries placeholders only; never
commit real secrets.

## Local reference caveats and production follow-ups

OpenBao runs with `server -dev` in the laptop reference for a small, fast
loopback stack; dev-mode data is ephemeral and its dev root token must never be
used outside local development. Production hardening is tracked in DEC-DP-030:
durable raft/file storage on a bind mount, auto-unseal/AppRole and TLS, broker
lease/TTL-aware caching and rate limiting, secret rotation and break-glass
runbook, governed bootstrap automation, and provider-adapter conformance tests
for an alternative backend (e.g. cloud secret manager).

## Verification

- Unit/API tests cover caller 401/403, missing/disallowed prefixes, provider
  404/503 fail-closed errors, secret-value redaction from errors/audit and
  OpenBao request contract; OpenBao live smoke is a follow-up with the full
  compose stack.
- Cross-project: the control plane's provider-neutral `HttpSecretBrokerClient`
  resolves `secret://control-plane/...` references through this broker API and
  never imports OpenBao/provider SDKs.
