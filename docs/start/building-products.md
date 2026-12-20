# Building products on the platform

A **data product** is a governed, discoverable output with a defined owner,
contract and consumption path. On this platform a product can be a table, a
semantic metric, a REST endpoint, an export for BI, a dashboard or an agent
tool. The platform supplies the storage, catalog, compute, semantic layer and
serving surfaces; your product supplies the business meaning and the contract.

## The layers

| Layer | Tables | Use it for |
| :--- | :--- | :--- |
| Bronze | `unity.bronze.trips` | Durable raw event history and replays |
| Lambda | `unity.lambda.trips` | Batch + speed view with the authoritative batch layer |
| Kappa | `unity.kappa.trips` | Streaming-only view for the kappa comparison |
| Kappa (Flink) | `unity.kappa_flink.trips` | Flink streaming output for the three-way comparison |
| Observability | `unity.obs.*` | Logs, metrics, traces, audit and rollups |
| Operations | `unity.ops.reconciliation` | Pipeline comparison metrics |
| Exports | `unity.exports.trips_by_vendor` | BI-facing external table with a contract |
| Quarantine | `unity.quarantine.trips` | Malformed events and DQ reasons |

Pick the narrowest layer that satisfies the product. Do not build a product on
a raw landing table when a curated table or semantic metric already exists.

## The build path

### 1. Define the consumer and the contract

Write the contract **before** the code. Every published table needs four
fields (DEC-DP-015):

- **Owner** — the team accountable for correctness and freshness.
- **Freshness SLA** — how stale the data may be.
- **Schema version** — what consumers can rely on.
- **Data classification** — public, internal or restricted.

Contracts live with the Ossie semantic models and are validated in CI by the
Ossie Spec Validator. A table without a valid contract cannot be bound by the
semantic layer.

### 2. Choose the access path

| Consumer | Path |
| :--- | :--- |
| SQL analyst / BI tool | [Kyuubi](../domains/compute/guides/kyuubi.md) over HiveServer2/JDBC |
| Python or notebook | Spark Connect or the [JupyterLab](http://127.0.0.1:8888) workspace |
| Application | Serving API, semantic API or ontology API over HTTP |
| External BI | `exports.*` external tables over JDBC |
| Agent | Documentation MCP for knowledge; platform APIs for data |
| Event-driven service | Kafka topics and the event-app pattern |

### 3. Build the transformation

Use the platform's Spark runtime and the existing pipeline conventions:

- Read from a governed table or Kafka topic.
- Write with Iceberg through the Unity Catalog REST surface.
- Use deterministic keys and idempotent writes where possible
  (DEC-DP-008).
- Keep checkpoints on the bind-mounted `data/checkpoints/` tree for streaming.
- Add a test that names the D4 relationship, e.g.
  `Test_REL_<SRC>_<TGT>_<NN>_<Behaviour>`.

The example jobs in `src/alembic_platform/compute/pipelines/` are the reference patterns: bronze load,
lambda speed layer, kappa streaming, telemetry landing, rollups,
reconciliation, maintenance and exports.

### 4. Model the business meaning

Add the product's datasets, metrics and dimensions to the Ossie models under
`src/alembic_platform/semantics/models/`. The semantic layer owns metrics, dimensions and joins;
the ontology layer owns platform metadata such as tables, pipelines and
ownership. Do not duplicate that metadata in the product.

Run the semantic validator with the same environment the verification script
uses (see `compose/verify/compute/verify-workloads.sh`). It checks that every bound table
exists in the catalog and that the contracts are valid.

### 5. Expose the product

Choose one or more surfaces:

- **Serving API** — add a FastAPI route that resolves the table through the
  catalog and returns curated JSON. Add Prometheus metrics if dashboards need
  them.
- **Cube + Metabase** — add a Cube measure/dimension and build a Metabase
  question or dashboard. Cube queries the governed export through DuckDB in the
  reference; see [Cube Core and Metabase](../domains/semantics/guides/cube-metabase.md).
- **Export** — publish an external Iceberg table under `exports.*` with a
  DEC-DP-015 contract. The Gold Export Publisher is the reference pattern.
- **Semantic API** — expose metrics and dimensions for BI and AI consumers.
- **Dashboard** — provision Grafana panels from the serving API or the
  Prometheus metrics store. Avoid plugin-only datasources.
- **Notebook** — add a read-only example under `src/alembic_platform/compute/notebooks/` for
  interactive discovery.
- **Agent tool** — expose a read-only, allow-listed function; do not give an
  agent arbitrary SQL.

### 6. Instrument and verify

- Emit OpenTelemetry logs, metrics and traces to the collector.
- Add a dashboard or a serving metric for product health.
- Add a data-quality check and quarantine path for malformed input.
- Add the D4 annotations (`@arch-id`, `@arch-rel`) and a test marker.
- Run the platform verification scripts and record evidence under
  `docs/evidence/`.

## Worked example: vendor revenue product

A minimal product that answers "which vendor generated the most revenue?":

1. **Contract** — owner `data-platform-team`; freshness 5 minutes; schema
   version `1`; classification `public: open data`.
2. **Source** — `unity.lambda.trips` (batch + speed view).
3. **Transformation** — aggregate by `vendor_id`:
   `COUNT(*) AS trips`, `SUM(fare_amount) AS revenue`,
   `AVG(trip_distance) AS avg_distance`.
4. **Semantic model** — define a `revenue` metric over the product table and
   bind it to the governed table.
5. **Serve** — add a serving API route or publish `exports.trips_by_vendor`
   (the reference export already does this).
6. **Verify** — query through Kyuubi, validate the contract, add a Grafana
   panel, and record the evidence.

The reference export `unity.exports.trips_by_vendor` is exactly this product,
materialized for BI consumers.

## Product checklist

- [ ] Consumer and contract written.
- [ ] Source table and layer chosen.
- [ ] Transformation is idempotent and has a DQ/quarantine path.
- [ ] Table registered in Unity Catalog with owner and classification.
- [ ] Ossie model and contract validated.
- [ ] Serving, export or API surface added.
- [ ] Telemetry, metrics and dashboard coverage added.
- [ ] D4 annotations and a named test added.
- [ ] Verification evidence recorded.
- [ ] Runbook or user-guide page written.

## Guardrails

- Do not write directly to the Unity Catalog metastore.
- Do not give agents arbitrary SQL or write credentials.
- Do not bypass the semantic layer for business metrics that other consumers
  rely on.
- Do not commit credentials or customer data.
- Do not build a product on a single Parquet file; use the catalog.
- Do not assume a planned capability exists. Check the architecture status or
  ask the [documentation MCP](../domains/docs/guides/mcp.md).

## Related reading

- [Architecture overview](../architecture/overview.md)
- [DEC-DP-015 — per-table data-product contracts](../decisions.md#dec-dp-015-per-table-data-product-contracts)
- [DEC-DP-008 — streaming semantics](../decisions.md#dec-dp-008-streaming-semantics-contract)
- [DEC-DP-012 — agent guardrails](../decisions.md#dec-dp-012-telemetry-trust-and-agent-guardrails)
- [Query cookbook](../domains/compute/guides/cookbook.md)
