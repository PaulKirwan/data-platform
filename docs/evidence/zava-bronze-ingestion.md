# Zava PostgreSQL → Bronze Dagster ingestion

- date: 2026-12-20
- scope: `SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`,
  `SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER`, `DP-T-018`, `DEC-DP-035`
- job: `zava_bronze_ingestion` (schedule `zava_bronze_ingestion_schedule`, 02:00 UTC)
- image: `data-platform/ingest:latest` (`src/alembic_platform/streaming/ingest/zava_bronze.py`)

## Behaviour

The platform-owned Dagster job resolves the source password from
`secret://control-plane/zava/postgres` through the KeyVault broker using an
OIDC client-credentials token for `svc-platform` (the token is exchanged for
a fresh UC access token at runtime). It launches a one-shot ingestion
container on `data-platform_default` that reads the non-vector base tables in
the configured PostgreSQL schema (`retail`) and overwrites
`platform.zava_bronze.<table>` Iceberg tables through Unity Catalog REST and
lakehouse S3. Each row carries `_source_table`, `_source_system`,
`_ingested_at` and `_ingestion_run_id`; vector/embedding tables are excluded.

Job code is authored and versioned in `data-platform`; the control-plane UI
authors pipeline assets and triggers registered jobs through
`POST /api/v1/workspaces/{workspaceId}/assets/{assetId}/ingestion-runs`.

## Verification

| Check | Result |
| :--- | :--- |
| Host unit tests (`tests/streaming/test_zava_bronze.py`) | 3 passed (discovery excludes embeddings/vector columns; metadata normalization; job/compose/provision wiring) |
| Compose config | valid (`docker compose config -q`) |
| Dagster GraphQL job inventory | `zava_bronze_ingestion` and `zava_bronze_ingestion_schedule` registered |
| Live job run | `RUN_SUCCESS` in ~6s |
| Bronze rows | 8 tables / 665,828 rows: categories 9, customers 50,000, inventory 3,392, order_items 414,241, orders 197,665, product_types 89, products 424, stores 8 |
| Unity Catalog | `platform.zava_bronze.{categories,customers,inventory,order_items,orders,products,product_types,stores}` MANAGED tables; columns include source columns + `_source_table`, `_source_system`, `_ingested_at`, `_ingestion_run_id` |
| Control-plane trigger | Pipeline asset `zava-bronze-ingestion` → UI **Trigger pipeline run** → HTTP 201, Dagster run `SUCCESS`, `ingestion_runs` persisted triggered status |
| Zava Playwright Test 07 | PASS live on control-plane v1.2.5 |

## Limits

- The default job targets the Zava PostgreSQL reference source/schema; other
  sources need platform job/compose configuration or a new platform-authored
  job.
- Source secret values are passed transiently in the one-shot container
  environment on the loopback reference network and are redacted from logs and
  errors; production should use workload identity/secret mounts.
- The pre-existing `platform.zava_bronze.raw` placeholder table from the legacy
  database asset deployment remains; ingested source tables are the real
  `zava_bronze.*` tables.
