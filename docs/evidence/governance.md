# Governance: Dex OIDC and enforced Unity Catalog authorization

- date: 2026-12-13
- Dex: `dexidp/dex:v2.46.1-alpine` (core service)
- Unity Catalog: OSS 0.7.0, **authorization enabled**
- Verification: `bash compose/verify/governance/verify-idp.sh` → **7 passed, 0 failed**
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

`compose/init/governance/provision-uc-authz.sh` is idempotent. It obtains each Dex subject,
creates/keeps the UC user, and applies the grants through the UC CLI with the
bootstrap admin token from `etc/conf/token.txt`.

## Client migration

`src/alembic_platform/compute/pipelines/uc_auth.py` exchanges Dex tokens for UC tokens and caches them.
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
4. **Token files are bootstrapped once and kept while valid.** `uc-token-init`
   now reuses an unexpired file instead of rotating on every compose run
   (`--force` is available for an explicit rotation). UC tokens still expire
   after 24 hours; the init container refreshes them when the file is expired,
   and clients that cached a token at startup must be restarted after expiry
   until a refresh sidecar is added.

## Verification

```bash
cd compose
bash compose/init/governance/provision-uc-authz.sh
bash compose/verify/governance/verify-idp.sh
bash compose/verify/storage/verify-foundation.sh
bash compose/verify/compute/verify-workloads.sh
bash compose/verify/serving/verify-apps.sh
bash compose/verify/semantics/verify-cube-metabase.sh
bash compose/verify/access/verify-dbcode.sh
bash compose/verify/compute/verify-orchestration.sh
```

`compose/verify/governance/verify-idp.sh` checks Dex discovery, client credentials, the UC token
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

Local result on 2026-12-15:

| Check | Result |
| :--- | :--- |
| Declared | 89 nodes / 169 relationships (88 active nodes / 155 active relationships) |
| Annotated | 88 nodes / 155 relationships; 128 test references |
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

## Telemetry instrumentation (complete)

`src/alembic_platform/core/telemetry.py` is a dependency-free OTLP/HTTP producer. It builds OTLP
JSON log, metric, trace and audit payloads, posts them to the collector on a
bounded background queue, and fails open when the collector is absent. The
FastAPI services use a common request middleware; the agent monitor/tools emit
job metrics, run spans and an audit record.

The collector now has four pipelines:

| Pipeline | Topic | Notes |
| :--- | :--- | :--- |
| `logs` | `telemetry.live.logs` | all non-audit log records |
| `logs/audit` | `telemetry.live.audit` | records with `kind=audit` |
| `metrics` | `telemetry.live.metrics` | OTLP gauges |
| `traces` | `telemetry.live.traces` | OTLP spans |

The collector's Kafka exporter uses `otlp_json`; the landing `envelope` column
stores that JSON. The flat envelope in
[`../telemetry-schema.md`](../reference/telemetry-schema.md) remains the logical
contract, but the collector-side flattening transform is still future work.

Instrumented in this batch:

- `CNT-SERVING.CMP-RESTAPI` — FastAPI request logs, metrics and spans.
- `CNT-SEMANTIC.CMP-SERVICE` — FastAPI request logs, metrics and spans.
- `CNT-ONTOLOGY.CMP-GRAPH` — FastAPI request logs, metrics and spans.
- `CNT-PORTAL` — FastAPI request logs, metrics and spans.
- `CNT-AGENTS` — monitor/tools logs, metrics, spans and `kind=audit` records.

Batch 2 adds:

- `CNT-EVENTAPPS` — trips and alerts consumers emit logs, metrics and spans.
- `CNT-INGEST` — seed-loader batch/stream jobs and the DLQ consumer emit logs,
  metrics, spans and quarantine audit records. The ingest image now builds
  from the `apps/` context so it includes `telemetry.py`.
- `CNT-ORCH.CMP-SCHEDULER` — Dagster export, reconcile and maintenance ops
  emit job duration metrics, logs and spans.
- `CNT-CHAOS` — the chaos drill emits an audit record and a
  `chaos.drill.passed` gauge to the collector.

Batch 3 completes the 11 remaining infrastructure and pipeline producers:

- `src/alembic_platform/observability/telemetry_agent.py` runs as the `telemetry-agent` sidecar. It uses the
  read-only Docker Engine API to tail real container logs and read container
  CPU/memory/network/PID stats, and runs HTTP/TCP availability probes for the
  targets in `iac/observability/otel/infra-targets.yaml` (Kafka, Flink, Kyuubi, Spark, Unity
  Catalog, Grafana, Prometheus, Lakehouse, Dex, notebooks). Logs become OTLP
  logs, container/probe gauges become OTLP metrics, and each probe becomes an
  OTLP span attributed to the target's `d4.arch_id`.
- Grafana's alert bridge also installs the FastAPI telemetry middleware
  directly.
- Spark pipeline entrypoints (`bronze_load`, `exports`, `kappa_stream`,
  `lambda_stream`, `maintenance`, `reconcile`, `replay`, `rollup`,
  `telemetry_landing`) run through `lib.run_job`, emitting logs, job-duration
  metrics and spans for `CNT-PIPELINES`. The shared helper moved to
  `src/alembic_platform/compute/pipelines/telemetry.py` so Spark containers that mount
  `src/alembic_platform/compute/pipelines` can import it; `src/alembic_platform/core/telemetry.py` remains a compatibility
  re-export.

All 19 `REL-*-TELEMETRY-01` relationships are now active with this page as
their plan reference (the portal relationship also references
`docs/evidence/portal.md`).

Limits of the infrastructure agent: the sidecar needs the Docker socket and
emits probe spans rather than native in-process traces for components without
an OpenTelemetry SDK; container gauges are runtime metrics rather than
application-internal metrics. Native Prometheus/Grafana/Flink exporters can be
added later without changing the relationship coverage.

## Verification

```bash
python3 -m pytest -q tests/observability/test_telemetry.py
bash compose/verify/observability/verify-telemetry.sh
```

`tests/observability/test_telemetry.py` covers payload shape, correlation and fail-open
behaviour. `compose/verify/observability/verify-telemetry.sh` starts a standalone collector and
checks the four `telemetry.live.*` topics receive the matching signal. Live
requests to serving, semantic, ontology and portal produced log, metric and
trace records in Kafka; the agent monitor produced logs, metrics, traces and
an audit record.

Batch 2 was verified live as well:

- the seed loader produced `ingest` logs, metrics and spans in batch and stream
  modes;
- the event-apps consumer produced `eventapps` logs, metrics and spans;
- a Dagster `export_job` run produced `orchestration` logs, metrics and spans;
- `scripts/operations/drill.sh` passed 11/11 and emitted a `chaos` audit record and
  `chaos.drill.passed` metric;
- the ingest build context change was exercised by rebuilding the ingest
  image and running both modes.

`compose/verify/serving/verify-apps.sh` passed 45/45 after the batch 2 changes, and
`compose/verify/docs/verify-docs.sh` remained 12/12. The Flink verification script now
passes `UC_TOKEN` explicitly and polls the submitted job ID instead of
assuming the first entry in the Flink overview.

Batch 3 verification:

- `pytest -q tests/observability/test_telemetry.py tests/observability/test_telemetry_agent.py` covers
  helper payloads, the Docker multiplexed log decoder, container stats
  conversion, probe failure handling, the target inventory and `run_job`.
- Live `telemetry-agent` emitted logs, metrics and probe spans for all ten
  infrastructure targets; the consumer check saw `kafka`, `flink`, `kyuubi`,
  `spark`, `unitycatalog`, `grafana`, `prometheus`, `lakehouse`, `idp` and
  `notebooks` in the logs, metrics and traces topics.
- A `run_job` smoke run from the Spark container produced `pipelines` records
  in the logs, metrics and traces topics.

Agent capability verification:

- `docs_mcp.py --brief` returned `DOCS-MCP-OK` with five data sources, three
  access-path results, a connection recipe and the product guide.
- `tools.py --sql "SELECT COUNT(*) AS n FROM unity.kappa.trips"` returned
  `TOOLS-SPARK-SQL-OK` as `svc-agents`; a `DROP TABLE` attempt was rejected
  with `TOOLS-SPARK-SQL-FAILED` before reaching Spark.
- `monitor.py` published three findings; `evaluate.py --incident
  INC-HEALTHY-01` consumed them from Kafka and read 10 `obs.audit` rows via
  UC, returning `EVAL-OK score=1.0`.
- Full `compose/verify/serving/verify-apps.sh` passed 50/50 after adding the docs-MCP,
  Spark-SQL, rejection and evaluation checks.

The telemetry backlog is complete.

## Agent capabilities (DEC-DP-012)

- **Documentation grounding** — `src/alembic_platform/agents/docs_mcp.py` uses the docs MCP
  client to fetch `platform_overview` (active versus planned capabilities),
  access-path and table-layer search results, the data-source catalog, the
  Kyuubi connection recipe and the product-building guide before tools act
  (`REL-AGENTS-DOCS-01`).
- **Read-only Spark SQL** — `src/alembic_platform/agents/spark_sql.py` validates statements
  against a read-only allow-list, rejects DDL/DML/multi-statement input, sets
  the Spark Connect session's `unity` catalog token to `svc-agents`, applies
  row and wall-clock limits, and emits audit, log, metric and span records
  (`REL-AGENTS-SPARK-01`). `svc-agents` remains a SELECT-only UC principal.
- **Evaluation harness** — `src/alembic_platform/agents/evaluate.py` consumes the monitor's
  actual findings from Kafka `alerts`, reads telemetry audit evidence from the
  UC Iceberg `obs.audit` table as `svc-agents`, and scores findings against
  the recorded incidents in `src/alembic_platform/agents/incidents.json`
  (`REL-AGENTS-KAFKA-02`, `REL-AGENTS-UC-01`).

All four agent relationships are active with this page as their plan
reference. `src/alembic_platform/agents/tools.py` grounds through the docs MCP before serving
metadata, ontology, semantic and serving data, and exposes `--sql` for the
read-only Spark SQL path.

## D4 v1.7 continuous assurance pilot

D4 v1.7.0 is vendored with the v1.6 execution-governance artifacts. The pilot
uses:

- `d4.agents.yaml` — `AGENT-DP-BUILDER` (read/write/tests/lint, no
  deploy/delete/network) and `AGENT-DP-RELEASER` (adds deploy with a scoped,
  unexpired approval);
- `docs/planning/d4-v17.ewp.yaml` (`EWP-DP-D4-V17-01`) and
  `docs/planning/d4-v17.execution.yaml` (`RUN-DP-D4-V17-01`);
- `scripts/d4/collect-runtime.py` and `d4.registry.yaml`;
- CI steps in `.github/workflows/d4.yml` for agent/execution validation,
  runtime snapshot, drift, registry verify, assurance and portfolio, with all
  reports uploaded under `build/d4/`.

Pilot results on 2026-12-15:

| Check | Result |
| :--- | :--- |
| `runtime validate` | 88 components, 135 dependencies, 4 contracts; 0 errors/warnings |
| `d4 drift` | exit 0, clean; 137 active non-person relationship entries collapse to 135 unique dependency pairs |
| Deploy without approval | exit 1 with `D4-G097` (EWP deny) and `D4-G098` (missing approval) |
| `d4 assure --agents --execution --snapshot` | pass, 6 sections, 0 errors, 38 warnings |
| `d4 portfolio` | `warning` attention from the 38 warnings; drift `ok`; exit 1 |
| EWP lifecycle | `approved` → `in-progress` → `completed` with `EVD-DP-D4-V17-01` |

The 18 `PER-*` relationships are correctly excluded from runtime dependency
drift; their removal leaves 137 active non-person relationship entries and 135
unique observed `(source, target)` pairs.

Feedback for D4 v1.7:

- `d4_execute._match_path` applies `lstrip("./")` to action paths, which strips
  the leading dot from `.github/workflows/d4.yml` (`github/workflows/...`).
  The `.github/**` allow pattern then misses; the profiles currently carry a
  `github/**` workaround. Strip only a leading `./` prefix instead.
- With `d4.registry.yaml` present, `d4_linter.py --arch system.arch.yaml`
  auto-discovers the registry and compares the relative CLI path with the
  registry's absolute sidecar path, loading the same sidecar twice and raising
  267 `D4-L001` duplicate-ID errors. The vendored linter normalizes `--arch`
  paths with `os.path.abspath`; the upstream fix belongs in D4 v1.7.1.
- Runtime technology drift needs a collector mapping: declared `tech_stack`
  values mix languages, frameworks and product names, so the inventory
  collector omits `technology` rather than fabricating a match.
- The approval scope/expiry model fits deploy/delete actions; the execution
  request fields were sufficient for write, run-tests and run-lint actions.
- Portfolio correctly surfaces the existing 38 assurance warnings as
  `warning` attention while drift remains clean.

The next planning priority is orchestration/control-plane completion.
