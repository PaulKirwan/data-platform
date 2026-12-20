# Agent Engineering and Coding Standards — Alembic

These instructions apply to every human and agent contributing to the
`data-platform` repository. They complement `AGENTS.md`, `system.arch.yaml`,
`docs/decisions.md` and the evidence records under `docs/evidence/`.

## 1. Stack in use

- Python 3.11/3.12 services and tooling: FastAPI, Pydantic, pytest, PyYAML,
  PyJWT/cryptography, PyIceberg/PyArrow, confluent-kafka
- Vanilla HTML/CSS/ES-module web app served by nginx; Node.js 22 shared-module
  smoke tests
- Apache Spark 4.1 (Connect/Thrift Server) and 3.5 (Livy), Apache Flink 1.20/1.19,
  Apache Kafka 3.9, Apache Kyuubi, Trino, Unity Catalog OSS + Iceberg REST
- PostgreSQL 16/17, Supabase self-hosted, Cube Core, Metabase, Grafana,
  Prometheus, OpenTelemetry, OpenLineage/Marquez, Dagster
- Docker Compose, Bash verification scripts, Git, D4 v2.3.1 architecture/docs
- SQL/JSON Schema/OpenAPI contracts and OIDC/OAuth 2.0 identity

- **D4-first is mandatory:** before building, deploying or running verification
  for any behavioral or architecture change, update the D4 sidecar
  (`system.arch.yaml`), hand-written architecture/decision/ops docs, contracts
  and EWP/plan artifacts and recompile generated views/tickets. Never build
  first and retrofit documentation afterward.

## 2. Strict TDD: red → green → refactor

TDD is mandatory for every behavioral change in `apps/`, pipelines, scripts
with logic, web-app client code and tests.

1. **Red** — write a focused test first and run it. Confirm it fails for the
   intended reason (behaviour/assertion missing), not import or environment
   noise.
2. **Green** — implement the smallest change that makes it pass. Do not add
   unrelated features or speculative abstractions.
3. **Refactor** — improve structure/readability while tests stay green; rerun
   focused tests and then the relevant suite.
4. **Regression protection** — every authorization, contract, data-quality,
   idempotency, redaction or recovery defect gets a regression test.
5. **Never weaken tests to pass** — do not remove assertions, add blanket
   skips/xfails, bypass auth/contract checks or weaken verification scripts. If
   infrastructure is genuinely optional, make the test an explicit skip with a
   documented reason.
6. **Test levels:**
   - unit tests (`tests/test_*.py`) for transforms, payloads, parsers, policy/
     authz logic and client helpers;
   - API tests via FastAPI `TestClient` for status, error shapes, auth/RBAC,
     audit and telemetry;
   - contract tests for JSON Schemas/OpenAPI/Ossie/registry compatibility;
   - dataset/job tests for deterministic keys, idempotent writes, DQ/quarantine
     and replay semantics;
   - integration verification via the relevant `compose/verify-*.sh` script and
     D4 evidence record;
   - web-app tests reuse exported ES-module client functions through
     `src/alembic_platform/serving/webapp/smoke.mjs` and a headless/static check.
7. Keep tests deterministic: pin datasets/time/UUIDs where practical, isolate
   temp files, avoid live cluster dependence in unit tests and never use real
   credentials or customer data.
8. D4 relationship tests use the `Test_REL_<SRC>_<TGT>_<NN>_<Behaviour>` naming
   convention or an explicit `# Test_REL_...` marker near the test.
9. Integration/verification scripts are part of the test surface: they must
   fail non-zero on failure, avoid swallowing errors and print clear check
   counts.

## 3. Python and FastAPI standards

- Follow PEP 8/PEP 484 with type hints on public functions; use dataclasses/
  Pydantic models for structured config and payloads; keep functions cohesive.
- Preserve the existing service conventions: shared `src/alembic_platform/core/telemetry.py` OTLP
  helpers, common auth/RBAC helpers in `src/alembic_platform/core/authz.py`, explicit HTTP error
  statuses, dependency injection for clients/clocks when testability matters.
- FastAPI endpoints requiring auth must validate Dex/OIDC bearer tokens and
  enforce server-side roles/permissions via `src/alembic_platform/core/authz.py`; never trust
  client-supplied roles. Only health/public endpoints bypass auth intentionally.
- Telemetry is fail-open; authorization, contract validation and persistence
  gates are fail-closed. Do not log tokens, authorization headers, secrets,
  credentials, PII or sensitive ledger payloads.
- Use explicit exception types and bounded retries/timeouts. Do not broad-except
  silently; document intentional fail-open boundaries.
- Prefer standard library/pinned existing dependencies over adding packages;
  update `docs/reference/versions.md` for new pinned images/components and `d4.contracts.yaml`
  for new interface contracts.
- Keep pipeline jobs idempotent and deterministic (DEC-DP-008): stable keys,
  explicit checkpoints on bind-mounted `data/checkpoints/`, contract-first schemas,
  validation against Apicurio and quarantine on malformed records.

## 4. Data plane, Spark, Flink, Kafka and SQL

- All governed tables go through Unity Catalog/Iceberg REST; never write
  directly to the UC metastore or bypass the catalog.
- Use Iceberg/Iceberg REST client patterns pinned per `docs/reference/versions.md`; keep
  Spark 4.1 (Connect/Thrift Server) and 3.5 (Livy) paths explicit and tested.
- Kafka topics are created explicitly (auto-create disabled); preserve explicit
  retention, partitioning and DLQ/quarantine behavior; JSON payloads remain
  schema-registry validated where registered.
- SQL is parameterized, read/write paths are least privilege, and agent tools
  remain strictly read-only with row/time limits and statement validation.
- Data products declare ownership, freshness SLA, schema version and
  classification (DEC-DP-015); add contract/DQ/quarantine coverage and update
  semantic/Ossie models when metric/dimension contracts change.
- Preserve the `active` versus `planned` distinction in code, docs and tests;
  do not claim a capability exists before verification evidence is recorded.

## 5. Databases and durable state

- Schema/config changes use versioned migrations or idempotent init scripts;
  do not ad-hoc mutate durable stores.
- Use PostgreSQL transactions, constraints, UTC timestamps and parameterized
  queries; back up and restore bind-mounted state in chaos drills when adding a
  durable store (update DEC-DP-009 inventory).
- Supabase service-role/JWT secrets never leave server-side jobs; browser
  clients receive only the publishable anon key and user sessions. Supavisor
  usernames include the tenant suffix.
- Secrets live in git-ignored `compose/.env`; `.env.example` contains safe
  placeholders only. Never commit credentials, keys, tokens or customer data.

## 6. Web app and frontend standards

- Keep `src/alembic_platform/serving/webapp` dependency-free static HTML/CSS/ES modules unless a
  framework is explicitly planned. Runtime `config.js` injects only non-secret
  public values; never bake keys into images or expose service-role keys.
- Escape user/data-derived content before DOM insertion, preserve keyboard
  accessibility and responsive layout, and keep shared client functions
  exported so Node smoke tests cover signup/sign-in/catalog/Edge Function flows.
- If React/TypeScript is introduced later, use strict TypeScript, typed API
  clients, function components/hooks, accessible semantic components and
  component/integration tests (red-first).

## 7. Contracts, schemas and compatibility

- Define/update OpenAPI, JSON Schema, Ossie and Avro/registry contracts before
  implementing behavior changes; run contract validators and compatibility
  checks in CI (`d4.contracts.yaml`, `d4.py contracts compat`).
- Keep external interface shapes/versions compatible; breaking contract changes
  require an explicit decision, migration note and consumer impact assessment.
- Cross-project contracts (for example `docs/evidence/control-plane-integration.md`,
  `DEC-DP-029`) must be reflected in both repositories' D4 models/docs.

## 8. Observability, audit and security

- Emit OTLP logs, metrics, traces and `kind=audit` where appropriate through
  the existing telemetry helper/collector. Include `d4.arch_id` and correlation
  attributes; never include credentials or secrets.
- Mutations and control-plane actions record audit attribution, outcome and
  rationale; infrastructure probes and application metrics follow existing
  naming/target conventions in `iac/observability/otel/`, `prometheus/` and `src/alembic_platform/observability/telemetry_agent.py`.
- Preserve the Dex → UC token exchange/role model, least-privilege service
  identities, loopback-only reference networking and redaction/egress policies.
  Security boundary changes require review and D4 annotation updates.
- Container images are pinned to exact versions/digests, profiles/healthchecks
  stay explicit, and runtime state is bind-mounted under `data/` as documented.

## 9. Docker Compose, Bash and IaC

- Pin images to exact tags/digests; keep services loopback-only unless a
  topology decision explicitly says otherwise; add/keep health checks and
  least-privilege settings. Annotate Compose services with `ArchID` comments.
- Bash scripts start with `set -euo pipefail`, quote variables, use clear
  fail-fast errors, avoid destructive assumptions and never echo secrets.
- Verification scripts should rebuild/restart only what they need, wait with
  bounded health polls, print per-check outcomes and exit non-zero on failure.
- D4 IaC linkage uses `ArchID = "..."`/`arch_id = "..."` tags where applicable.

## 10. D4 documentation

- **Maintain planning and tracking artifacts for every increment:** update
  `docs/planning/plan.md`, `tasks.md`, `progress.md`, `status.md`, the relevant
  EWP/evidence/execution files and generated `tickets.md` before declaring work
  complete; do not rely on status/spike pages or commit messages alone.
 and repository workflow

- `system.arch.yaml` is the source of truth; never hand-edit generated `.mmd`,
  `.drawio`, `.puml`, `.dsl`, `.md` architecture pages or `.svg` exports.
- For sidecar changes: update IDs/statuses/types/annotations/`plan_refs`, run
  `compile-all.py` with `d4.views.yaml`, tickets, SVG export, PlantUML and
  Structurizr render scripts, docs nav/build/verification, policy/conformance,
  registry/EWP/evidence/execution validators and the linter before declaring
  done.
- Update `docs/decisions.md` for architectural choices, `docs/reference/versions.md` for
  new pinned components/images, `docs/evidence/` evidence for verified increments,
  and both projects for cross-repo requirements.
- Keep commits small and focused, explain what changed and exact verification
  commands/results, and never bypass hooks, CI, policy or security reviews.
- Documentation MCP is the read-only source of platform knowledge while
  running; report active versus planned capabilities honestly and cite page
  paths/sections when using docs.

## 11. Agent working agreement

- Read relevant code, tests, sidecar and docs before changing anything; preserve
  existing user work and unrelated edits.
- Follow red → green → refactor for every behavior change; keep production code
  in its established `apps/`, `src/`, `scripts/` or `iac/` location and avoid
  duplicate implementations.
- Prefer standard library/pinned dependencies; state assumptions and trade-offs;
  ask before destructive operations, secret changes, live data changes or public
  contract breaks.
- Report exact tests/verification run, remaining risks/follow-ups and the commit
  hash when done.
