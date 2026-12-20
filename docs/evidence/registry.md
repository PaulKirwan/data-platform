# Apicurio Registry and trip-event enforcement

- date: 2026-12-12
- Registry: `apicurio/apicurio-registry-sql:2.6.13.Final`
- Storage: PostgreSQL 16.9 (`data/registry-db/`)
- Verification: `bash compose/verify/streaming/verify-registry.sh` → **5 passed, 0 failed**

## What is registered

| Item | Value |
| :--- | :--- |
| Group | `default` |
| Artifact | `trip-event` |
| Type | JSON Schema (draft 2020-12) |
| Rule | `COMPATIBILITY=BACKWARD` |
| Producer contract | `src/alembic_platform/streaming/ingest/trip_event.schema.json` |

The schema covers every field in `trips.raw`, validates vendor IDs and taxi
zones, rejects additional properties, and requires the deterministic
`trip_key`.

## Producer enforcement

`seed_loader.py` reads `SCHEMA_REGISTRY_URL`. When set, it:

1. fetches the registered schema and creates it if missing;
2. fails closed if the registry copy differs from the checked-in contract;
3. installs the `BACKWARD` compatibility rule;
4. validates every payload with `jsonschema` before producing;
5. sends an invalid payload to `trips.dlq` with the validation message.

The compose `ingest` service sets `SCHEMA_REGISTRY_URL=http://registry:8080`,
so the product path is enforced. The direct producer invocation in
`compose/verify/serving/verify-apps.sh` also sets it. Batch parquet generation is unchanged.

## Evidence

```text
registry is ready
trip-event schema is registered
registry schema matches the producer contract
BACKWARD compatibility rule is enabled
producer validates against the registry (5/5)
```

The registry is loopback-only at `127.0.0.1:18081`; its PostgreSQL state is
bind-mounted at `data/registry-db/`. Registry auth is disabled in the reference
phase (DEC-DP-018); the next governance increment is OIDC/UC authorization.

## Limits

- JSON Schema is used instead of Avro wire-format serialization. The Kafka
  payload remains JSON; the registry is the compatibility gate.
- Registry availability is required for the compose ingest service. A registry
  outage fails the producer closed rather than dropping validation.
- Registry authentication and TLS are upgrade paths, like the rest of the
  loopback reference stack.
