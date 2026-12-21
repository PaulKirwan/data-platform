# Decision Log: Alembic

**Log ID prefix:** DEC-DP
**Maintained by:** data-platform-team
**Rule:** Decisions are append-only. Superseding a decision marks it `superseded`
and links to the replacement — never delete or rewrite an entry.

---

## DEC-DP-001 — Use D4 for architecture documentation

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM`

### Context

The platform is an exploration project whose value is as much the documented
architecture as the running code. Models, diagrams, planning tickets and code
annotations must not drift apart as the design evolves.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | D4 (`.arch.yaml` sidecar + compiled views) | source of truth is one YAML; diagrams/tickets deterministic; linter enforces traceability | young tooling; discipline required |
| 2 | Hand-maintained diagrams + tickets | zero setup | guaranteed drift |

### Decision

Use D4: `system.arch.yaml` is the architecture source of truth; Mermaid views
and the work breakdown are compiled; the linter gates merges.

### Consequences

- **Positive:** diagrams and tickets never drift; annotations tie code to design.
- **Negative / Accepted costs:** vendor the D4 tools; every model change requires a recompile.
- **Follow-ups:** scaffold committed with the initial model.

---

## DEC-DP-002 — Storage layer is the laptop filesystem, bind-mounted

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-LAKEHOUSE`, `SYS-DATA-PLATFORM.CNT-KAFKA`, `SYS-DATA-PLATFORM.CNT-UC`

### Context

The model implementation runs on a laptop. Durable state must be inspectable
as plain files, survive container restarts, and need no cloud account.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Bind-mounted host directories (top-level dir + subdirectories) | transparent, durable, no cloud | laptop disk I/O; volume semantics differ from cloud block storage |
| 2 | Named Docker volumes | encapsulated | opaque; harder to inspect and back up |
| 3 | Cloud object storage | production parity | account, cost, offline-hostile |

### Decision

Mount host directories into containers: MinIO data under `data/lakehouse/`,
Kafka log dirs under `data/kafka/`, Unity Catalog metadata under `data/uc/`.

### Consequences

- **Positive:** crash-and-recover drills are truly durable; state is auditable.
- **Negative / Accepted costs:** performance and consistency differ from cloud deployments.
- **Follow-ups:** compose file layout for the mount points.

---

## DEC-DP-003 — Observability rides the platform's own components

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-TELEMETRY`, `SYS-DATA-PLATFORM.CNT-GRAFANA`, `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-TELEMETRY`, `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-REPLAY`

### Context

We need consistent log capture, realtime interaction views, and replay of
system behaviour. The platform is the right place to prove that an open
data stack can carry its own telemetry.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Native capture-and-replay: OTel Collector → Kafka → Spark streaming → Iceberg observability tables; replay by re-emitting table windows to Kafka; Grafana over the platform's query API | dogfoods the stack; telemetry becomes queryable governed data; replay is deterministic | higher latency than a dedicated metrics store; Spark not designed for low-latency metrics |
| 2 | Dedicated observability stack (Prometheus/Loki/Tempo) | proven realtime story | parallel infrastructure to operate; telemetry outside the governed lakehouse |

### Decision

Adopt option 1 as the primary path. All instrumented containers export OTLP to
the collector; the collector exports envelopes to Kafka; the Telemetry Pipeline
lands logs/metrics/traces as Iceberg tables; the Replay Engine re-emits chosen
windows; Grafana visualizes live and replayed views through the Curated Data API.

### Consequences

- **Positive:** one pipeline to operate; observability data is governed and replayable.
- **Negative / Accepted costs:** realtime dashboards have streaming latency; acceptable for a model implementation.
- **Follow-ups:** telemetry schema (OTel → Iceberg) design.

### Amended 2026-12-06 (third-pass review)

The Metrics Store (Prometheus, DEC-DP-019) is adopted as the **plugin-free
metrics path**: it scrapes serving-derived gauges and feeds Grafana metric
panels. Rejected option 2 is therefore partially adopted — but only for
aggregate serving metrics. The governed telemetry record, replay and
log/trace/rollup views remain on the Iceberg path (OTel → Kafka → Iceberg →
serving → Infinity), so the DEC-DP-003 decision stands for the event path.

---

## DEC-DP-004 — LLM access via the local-ai-tools Workbench Model Gateway

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-AGENTS.CMP-LLMCLIENT`, `EXT-MODELGW`

### Context

The agentic layer needs LLMs. The user's existing `~/repos/local-ai-tools`
repo already implements the abstraction: the llama.cpp Workbench Model Gateway,
an OpenAI-compatible service fronting local llama.cpp servers and remote
OpenAI-compatible providers, with model metadata, capacity leases and
contract versioning.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Workbench Model Gateway as the single provider seam | abstraction already built and contracted; local+remote routing and fallback included; no model lifecycle code here | external dependency on a sibling repo being healthy |
| 2 | Platform-owned Ollama container | self-contained | duplicates provider abstraction; locks to one local runtime |
| 3 | Direct SDK calls per provider | simple | no abstraction; provider lock-in |

### Decision

Treat the Model Gateway as the only LLM seam: agents implement its published
contract from `packages/contracts`; local-vs-remote selection is gateway
routing and invisible to the platform.

### Consequences

- **Positive:** zero LLM plumbing in the data platform; HA/fallback policy reused.
- **Negative / Accepted costs:** platform agents degrade if the Workbench is down — model calls fail explicitly by contract design.
- **Follow-ups:** contract-version compatibility check in the gateway client.

### Amended 2026-12-12 (Metabase AI)

Metabase's AI features use the same Model Gateway through its OpenAI-compatible
`/v1` surface, configured as a vLLM provider in Metabase:
`MB_LLM_VLLM_API_BASE_URL=http://host.docker.internal:8699/v1`,
`MB_LLM_VLLM_API_KEY` = the Workbench gateway token, and
`MB_LLM_METABOT_PROVIDER=vllm/deepseek-v4.1-flash`. Metabase reaches the
host gateway through `host.docker.internal` and `MB_LLM_ALLOWED_NETWORKS=allow-private`.
The gateway remains the only LLM seam; no provider credentials enter Metabase
other than the gateway token.

---

## DEC-DP-005 — Agents connect through a semantic ontology layer

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-ONTOLOGY`, `SYS-DATA-PLATFORM.CNT-SEMANTIC`, `SYS-DATA-PLATFORM.CNT-AGENTS`

### Context

Agents must interrogate data and monitor the platform without hard-coding
knowledge of tables, metrics or pipelines. Machine-readable grounding is needed.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Ontology layer harvested from UC metadata + Ossie models + the D4 sidecar itself | single grounding point; lineage and ownership machine-readable; architecture-as-ontology | another moving part |
| 2 | Agents read the catalog directly | fewer layers | agents must rediscover semantics per session; metric drift |

### Decision

Build the ontology layer: entities and relations harvested from the catalog,
the Ossie semantic models, and this repository's `system.arch.yaml`. Agents
resolve entities and lineage there, fetch metric definitions from Ossie, and
execute via Spark Connect.

### Consequences

- **Positive:** agents are grounded and stable across schema changes; the D4 sidecar becomes executable metadata.
- **Negative / Accepted costs:** freshness depends on the ontology builder cadence.
- **Follow-ups:** ontology schema and harvest jobs.

### Amended 2026-12-18 (lineage capture tier)

The lineage gap is now addressed by the OpenLineage/Marquez tier described in
DEC-DP-026; the ontology graph still contains catalog, semantic and curated
relations, with importing Marquez lineage edges as the next step.

### Amended 2026-12-18 (manual curation surface)

`src/alembic_platform/semantics/ontology/curation.yaml` is the Git-reviewed manual curation manifest;
the builder validates required fields and unique entity IDs, validates that
every curated relation endpoint exists in the combined catalog/semantic/
curation graph, merges the manifest on rebuild and the ontology API exposes it
read-only at `GET /curation`. `REL-ENG-ONTOLOGY-01` is active. Evidence:
`docs/evidence/smaller-gaps.md`.

---

## DEC-DP-006 — NYC TLC open data as the common data domain

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `EXT-TLC`, `SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER`

### Context

Batch loads and streaming simulation need one coherent, public, license-free
data domain.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | NYC TLC trip records | years of history (batch), trip events replay naturally as a stream, well understood | US-centric schema |
| 2 | OpenSky flights | naturally streaming | noisier data quality |
| 3 | Bike-share GBFS | simple | lower volume |

### Decision

Use NYC TLC trip data: the seed loader batch-loads historical parquet into
Bronze tables and streams replayed trips as a simulated live feed for both
lambda and kappa pipelines.

### Consequences

- **Positive:** one domain across batch, streaming, serving, semantics and agents.
- **Negative / Accepted costs:** dataset downloads needed on first seed.
- **Follow-ups:** dataset selection and version pinning.

### Amended 2026-12-18 (real TLC download and normalization)

The dataset is now real TLC monthly parquet, pinned by URL, byte count and
SHA-256 in `src/alembic_platform/streaming/ingest/tlc_datasets.json`. The reference dataset is green taxi
May 2024 (1.45 MB, 61,003 source rows), with yellow May 2024 also pinned. The
loader retries HTTPS downloads with exponential backoff, verifies checksums,
normalizes TLC columns (`VendorID`, `tpep_*`/`lpep_*`, zones, passenger count,
distance, fare) to the checked-in trip-event contract, drops out-of-month or
contract-invalid rows (9 rows in May 2024), and derives the deterministic
composite `trip_key`. Batch and stream default to real TLC data; the synthetic
stand-in remains opt-in via `--source synthetic`. Evidence:
`docs/evidence/tlc-ingestion.md`.

---

## DEC-DP-007 — High availability demonstrated by a chaos harness

- **Date:** 2026-12-05
- **Status:** superseded by DEC-DP-009
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-CHAOS`

### Context

The platform must survive partial failure, and we want to watch it recover.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Compose health checks + replicas where allowed + chaos harness that crashes components and records recovery evidence | drills the real recovery path; evidence-driven | single-host limits true multi-node HA |
| 2 | Trust component defaults | no extra work | unverified recovery claims |

### Decision

Every component runs with health checks and replicas where the technology
allows (multi-broker Kafka, replicated MinIO, redundant UC/Spark serving
processes). The Chaos Harness kills components on demand or schedule and
verifies recovery, with the platform's own telemetry providing the evidence.

### Consequences

- **Positive:** recovery claims are demonstrated, not asserted.
- **Negative / Accepted costs:** single laptop cannot model full multi-node HA.
- **Follow-ups:** drill scenarios and recovery SLOs per component.

### Amended 2026-12-05 (second-pass review)

- The inventory now also includes the Dagster metadata store
  (`DAGSTER_HOME` SQLite, bind-mounted at `data/orch/`) and the backup
  destination itself (`data/backups/`, written by backup jobs with an
  explicit retention policy).
- UC's metastore decision (PostgreSQL, `data/ucdb/`) is part of this
  inventory; governance phase 1 is revised by DEC-DP-014.
- **Amended 2026-12-06:** the Prometheus Metrics Store adds a durable store,
  `data/prometheus/` (TSDB blocks), covered by the same backup/restore drills.

---

## DEC-DP-008 — Streaming semantics contract

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team (architect review)
- **Traceability:** `SYS-DATA-PLATFORM.CNT-INGEST.CMP-DLQ`, `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-REPLAY`

### Context

The design asserted no delivery semantics: no DLQ consumer, no quarantine
path, no idempotency keys, no event-time policy, and replayed telemetry was
indistinguishable from live telemetry. Without shared semantics the
lambda/kappa comparison is meaningless.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | At-least-once + idempotent consumers keyed on a deterministic composite trip key | robust, simple, standard | consumers must dedupe |
| 2 | Exactly-once end to end | strongest guarantee | impractical across Kafka/Spark/Iceberg on a laptop |

### Decision

1. Delivery: at-least-once everywhere; every consumer dedupes on a
   deterministic composite trip key (vendor, pickup datetime, pickup location
   id) since TLC records have no unique ID.
2. Event time is preserved as TLC event time; the simulated ingest clock
   drives processing time; streaming jobs use event-time watermarks with
   explicit late-data policy.
3. A dead-letter topic with the DLQ consumer and quarantine tables closes the
   failure loop; DQ rules attach metadata to quarantined events.
4. Replayed telemetry is isolated on replay topics and stamped
   `replay_id`/`is_replay`; the telemetry pipeline consumes the live topic
   only.
5. Structured Streaming checkpoints live on bind-mounted host directories
   (`data/checkpoints/`).

### Consequences

- **Positive:** the comparison and the monitoring claims rest on defined semantics.
- **Negative / Accepted costs:** composite keys are a convention, not a physical key.
- **Follow-ups:** schema definitions for trip events and telemetry.

### Amended 2026-12-18 (Bronze replay implementation)

The loader's `replay` mode reads `platform.bronze.trips` through PyIceberg /
Unity Catalog REST + S3 using the read-only `svc-serving` token, filters the
`pickup_datetime` window `[from-time, to-time)`, validates each event and
re-streams it to Kafka (`trips.raw` or `--topic`) at a configurable rate.
`REL-INGEST-LAKEHOUSE-03` is active. Evidence:
`docs/evidence/tlc-ingestion.md`.

---

## DEC-DP-009 — Durable state inventory, backup/restore drills, and honest HA wording

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team (architect review)
- **Traceability:** `SYS-DATA-PLATFORM.CNT-CHAOS`, `SYS-DATA-PLATFORM.CNT-UC.CMP-DB`

### Context

The previous claims overstated the platform: "all durable state on bind
mounts" omitted the UC metastore (PostgreSQL), Grafana state, registry
storage, streaming checkpoints, notebooks and the ontology store; "replicas
where the technology allows" implied load-balanced HA that a single-host
Compose stack does not provide.

### Decision

1. Durable-state inventory (all bind-mounted): `data/lakehouse/` (MinIO),
   `data/kafka/` (partition logs), `data/ucdb/` (UC PostgreSQL metastore),
   `data/checkpoints/` (Spark Structured Streaming), `data/notebooks/`,
   Grafana state (SQLite), Apicurio Registry storage, ontology SQLite store.
2. The chaos harness scope includes disk loss and backup/restore for every
   store above, not just process restarts.
3. HA wording corrected: single host; health checks everywhere; recovery is
   process-level plus data durability. No load balancer is modelled.
4. UC runs with a PostgreSQL metastore (documented setup), replacing the
   earlier "bind-mounted metadata" shortcut.
5. Compose is organized in profiles: core / observability / agents.

### Consequences

- **Positive:** claims match the reference environment; catalog state is first-class.
- **Negative / Accepted costs:** true multi-node HA is out of scope for the laptop.
- **Follow-ups:** per-component recovery SLOs recorded as drill evidence.

### Amended 2026-12-12 (Cube Core + Metabase)

`data/metabase/` is added to the durable-state inventory: the PostgreSQL
application database for Metabase (users, dashboards, questions and settings).
It is separate from the Unity Catalog metastore. Cube Core uses the in-memory
cache/queue and has no durable Cube Store in the reference, so there is no
additional Cube data directory to back up.

Backup/restore coverage: `scripts/operations/drill.sh` drill 7 runs `pg_dump` on the
Metabase app database, restores the custom-format dump into a scratch
database and verifies that the **TLC Trip Analytics** dashboard is present.
The live database is not modified. A portable dump can also be produced with
the same `pg_dump` command described in the Cube/Metabase user guide.

### Amended 2026-12-18 (lineage and Supabase durable state)

OpenLineage and the self-hosted Supabase stack add bind-mounted durable stores:

- `data/marquez-db/` — Marquez metadata (namespaces, jobs, datasets, runs);
- `data/supabase/db/` — Supabase PostgreSQL data;
- `data/supabase/db-config/` — Supabase PostgreSQL custom configuration,
  including the generated pgsodium root key (seeded from
  `iac/serving/supabase/postgres-config/` on first start);
- `data/supabase/storage/` — Supabase Storage file objects;
- `data/supabase/snippets/` — Studio SQL snippets (application state);
- `data/supabase/deno-cache/` — Edge Runtime module cache (disposable).

These stores survive container restarts through their bind mounts. The
existing chaos drill suite does not yet include logical `pg_dump`/`pg_restore`
drills for the Marquez and Supabase databases; adding those drills is a
follow-up rather than claiming backup/restore coverage that is not implemented.

---

## DEC-DP-010 — Controlled lambda/kappa comparison and log retention

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team (architect review)
- **Traceability:** `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-RECONCILE`, `SYS-DATA-PLATFORM.CNT-PIPELINES.CMP-KAPPA`

### Context

Kappa's premise needs a replayable log, and Kafka on a laptop cannot retain
years of TLC history. The lambda and kappa pipelines also targeted the same
tables with no separation, and the "for comparison" purpose had no defined
metrics.

### Decision

1. Log strategy: **hybrid**. Kafka retention is finite (per-topic policies);
   the Bronze Iceberg tables are the durable replay log for the domain. The
   seed loader can rebuild any event window from Bronze into Kafka.
2. Lambda and kappa commit to separate schemas (`lambda.*` vs `kappa.*`) so
   they cannot conflict.
3. The Reconciliation Job compares the two views (row counts, checksums,
   freshness, latency) and publishes comparison metrics.
4. Success criteria for the comparison are the reconciliation metrics on a
   Grafana dashboard: correctness (checksum match), end-to-end latency per
   path, and operator cost (jobs run, data processed).

### Consequences

- **Positive:** the comparison is controlled and measurable; kappa rebuilds from Bronze.
- **Negative / Accepted costs:** kappa's "pure log" premise is approximated by Bronze.
- **Follow-ups:** reconciliation metric definitions.

### Amended 2026-12-05 (second-pass review)

The Bronze→Kafka rebuild path is now modelled explicitly:
`REL-INGEST-LAKEHOUSE-03` (seed loader reads Bronze) with the loader feeding
the producer (`REL-INGEST-KAFKA-02`), and reconciliation metrics are written
to a table (`REL-PIPELINES-UC-09`) so the comparison dashboard has a data
source through the serving API.

**Amended 2026-12-06:** the comparison becomes **three-way** — lambda batch,
Spark kappa and Flink kappa (`kappa_flink`, DEC-DP-019). The reconciliation
job reads all three (NULL metrics for engines not yet deployed) and the
dashboard shows the three-way ratios.

**Amended 2026-12-06 (engine DQ semantics):** the ratios are not a
like-for-like correctness score. Spark's JSON reader silently nulls malformed
fields; Flink fails hard unless `json.ignore-parse-errors` is enabled, which
drops the record. Neither kappa read quarantines malformed events — the DLQ
covers the ingest producer path. `docs/evidence/flink.md` records the detail;
dashboards should read the ratios with this caveat.

---

## DEC-DP-011 — Governance scope: identity, secrets, TLS, audit

- **Date:** 2026-12-05
- **Status:** superseded (phase-1 scope) by DEC-DP-014
- **Deciders:** data-platform-team (architect review)
- **Traceability:** `SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ`, `SYS-DATA-PLATFORM.CNT-EVENTAPPS.CMP-CONSUMER`

> Superseded note: the audit claim below was corrected by DEC-DP-014 — UC OSS
> has no audit-log facility, so access auditing in the reference phase is
> limited to captured server logs. The identity phase-1 scope was also
> revised: an OIDC provider is now part of phase 1. Historical text retained
> unmodified per the log's append-only rule.

### Context

The governance claim ("identity, privileges, audit for all table access")
had no identity provider, secret store, certificates or audit sink, while UC
runs with authorization disabled by default locally.

### Decision

Phased governance:

1. **Reference phase (build):** UC users and privileges via the UC privilege
   model; per-service static credentials held in git-ignored env files;
   compose-network isolation; catalog audit events exported onto the
   telemetry stream (the audit sink is the governed observability tables).
2. **Upgrade phase (future):** OIDC provider (Dex or Keycloak), TLS with an
   internal CA, credential rotation.

The alert/finding loop is closed in the reference phase: event-driven apps
consume alert topics and route notifications.

### Consequences

- **Positive:** governance claims are scoped honestly; audit exists from day one.
- **Negative / Accepted costs:** static credentials and no TLS in phase 1.
- **Follow-ups:** OIDC/TLS spike.

---

## DEC-DP-012 — Telemetry trust and agent guardrails

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team (architect review)
- **Traceability:** `SYS-DATA-PLATFORM.CNT-TELEMETRY.CMP-COLLECTOR`, `SYS-DATA-PLATFORM.CNT-AGENTS.CMP-EVAL`

### Context

Observability was circular (telemetry rides Kafka/Spark, so recovery
evidence dies with the platform), lossy (drop-oldest under backpressure),
unredacted, and agent tooling was unguarded and unevaluated.

### Decision

1. The collector uses a persistent file-backed buffer and retries until
   durable; drop-oldest is removed from the resilience policy.
2. An external dead-man's switch (host-level cron outside the platform)
   alerts when the telemetry pipeline itself stops.
3. A redaction processor scrubs credentials/secrets at the collector; the
   egress policy for the Model Gateway keeps sensitive prompts on local
   models and allows only non-sensitive prompts to reach remote providers.
4. The telemetry schema is defined before build (moved out of follow-ups).
5. Agent guardrails: read-only principal, per-query row/time/cost limits,
   allow-listed tools, action audit onto the telemetry stream.
6. The Agent Evaluation Harness scores monitoring findings against recorded
   incidents so the prototype monitoring system is verifiable.

### Consequences

- **Positive:** evidence survives platform outages; agents are constrained and measurable.
- **Negative / Accepted costs:** the dead-man's switch is outside the platform boundary.
- **Follow-ups:** telemetry schema spec; evaluation harness metric definitions.

---

## DEC-DP-013 — Version pinning and the pre-build integration spike

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team (architect review)
- **Traceability:** `docs/reference/versions.md`

### Context

The full stack is ~20 containers on one laptop, and compatibility has known
rough edges: Livy 0.9.0 pairs with Spark 3.x; UC's credential vending
against local MinIO has an open upstream issue (unitycatalog#844).

### Decision

Maintain `docs/reference/versions.md` as the pinned version matrix. Before any
component is treated as buildable, run the integration spike: UC + PostgreSQL
+ MinIO + Spark round-trip with vended credentials, plus the UC + Postgres
metastore path. Compose profiles keep the stack runnable on modest hardware.

### Consequences

- **Positive:** build starts against a verified, pinned stack.
- **Negative / Accepted costs:** some desired versions may be revised by the spike.
- **Follow-ups:** run the spike; record results in docs/reference/versions.md.

---

## DEC-DP-014 — Governance phase 1 revised: authorization enabled with Dex OIDC

- **Date:** 2026-12-05
- **Status:** superseded (phase-1 authorization enablement) by DEC-DP-018 (supersedes the phase-1 scope of DEC-DP-011)
- **Deciders:** data-platform-team (architect second-pass review)
- **Traceability:** `SYS-DATA-PLATFORM.CNT-IDP`, `SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ`

### Context

UC OSS enforces privileges only when `server.authorization=enable`, which in
turn requires an identity provider (users authenticate with the IdP and
exchange tokens at `/auth/tokens`). There are no groups or service principals
— every grant names an individual user. So an IdP is part of enabling
enforcement, not an upgrade path. Separately, UC OSS documents no audit-log
facility, so the earlier claim that UC "emits audit events onto the telemetry
stream" had no producer.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Minimal OIDC provider (Dex) in phase 1; authorization enabled | governance claim is true; per-user grants possible | one more container in the core profile |
| 2 | Keep authorization disabled in phase 1 | smaller stack | the governance claim would be false |

### Decision

1. Add `CNT-IDP` (Dex) to the core profile. UC exchanges and verifies OIDC
   tokens (`REL-UC-IDP-01`); every service and person holds a distinct
   identity (no service principals — per-service identities are UC users).
2. Catalog authorization runs enabled end to end in phase 1. TLS remains an
   upgrade path; tokens and client secrets live in git-ignored env files.
3. Audit claim corrected: UC OSS has no audit-log facility. In the reference
   phase, access auditing is limited to captured UC server logs riding the
   telemetry stream (`REL-UC-TELEMETRY-01`); a full audit facility is the
   upgrade path.
4. `REL-AGENTS-IDP-01`: agents authenticate as a distinct read-only UC user.

### Consequences

- **Positive:** "privileges enforced on every request" is now true of the reference environment.
- **Negative / Accepted costs:** no TLS and no audit facility in phase 1, stated honestly.
- **Follow-ups:** Dex configuration; TLS spike.

### Amended 2026-12-05 (closeout review)

Identity scope clarified: **phase 1 is per-service identities**. Persons
reach governed data through front-door service identities (Jupyter, Spark
Connect, Thrift Server); UC sees the service user, not the person. Per-person
end-user context propagation (token forwarding / impersonation) is the
upgrade path, required before per-person grants and audit are achievable.

---

## DEC-DP-015 — Per-table data-product contracts

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team (architect second-pass review)
- **Traceability:** `SYS-DATA-PLATFORM.CNT-SEMANTIC.CMP-VALIDATOR`

### Context

Tables bound by the semantic layer and consumed by agents had no per-table
contract: owner, freshness/SLA, schema version and classification. Job SLAs
(orchestrator) are not data-product SLAs.

### Decision

Every published table carries a data-product contract with four required
fields: **owner**, **freshness SLA**, **schema version**, and **data
classification**. Contracts live as declarative metadata alongside the Ossie
models and are validated in CI by the Ossie Spec Validator (which already
verifies bound tables). A table without a valid contract cannot be bound by
the semantic layer.

### Consequences

- **Positive:** consumers (agents, BI, semantic layer) can trust table-level guarantees.
- **Negative / Accepted costs:** contract authoring is mandatory per table.
- **Follow-ups:** contract schema; freshness measurement.

---

## DEC-DP-016 — Lakehouse object store runs the Silo MinIO fork

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team (spike finding)
- **Traceability:** `SYS-DATA-PLATFORM.CNT-LAKEHOUSE`

### Context

MinIO archived its community edition during 2026 (source-only from late
2025, repository archived April 2026) and removed `minio/minio` and
`minio/mc` from Docker Hub in September 2026; quay.io now refuses anonymous
pulls and `dl.min.io` returns 410 for binaries. The first build spike hit
this immediately: the documented image does not pull on any fresh machine.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | `pgsty/silo` (community MinIO fork) | per-version tags, anonymous pulls, same S3 API/env/`mc`/healthcheck/on-disk format; zero code change | depends on a small third-party fork; AGPL lineage |
| 2 | `rustfs/rustfs` | Apache-2.0 own codebase | different project; client tooling absent |
| 3 | Chainguard `cgr.dev/chainguard/minio` | maintained | `latest`-only, non-root user needs chown, digest changes |
| 4 | Build MinIO from source at pinned tag | fully controlled | build maintenance burden |

### Decision

Run `pgsty/silo:RELEASE.2026-10-26T00-00-00Z` as the S3-compatible object
store for the lakehouse, pinned. Sidecar `tech_stack` updated to
"pgsty/silo (MinIO fork, S3 API)" so the model names the actual product.
If Silo becomes unmaintained, RustFS is the fallback candidate.

### Consequences

- **Positive:** the spike (and every fresh machine) can pull the stack; S3 contract unchanged.
- **Negative / Accepted costs:** fork dependency for the most durable component.
- **Follow-ups:** re-evaluate if the upstream project ships again; record digest at spike completion.

---

## DEC-DP-017 — Dual-generation Spark access paths

- **Date:** 2026-12-05
- **Status:** accepted
- **Deciders:** data-platform-team (spike stage 2 evidence)
- **Traceability:** `SYS-DATA-PLATFORM.CNT-SPARK`, `docs/evidence/dec-dp-013-stage2.md`

### Context

The spike proved that UC 0.7.0's Iceberg REST surface (managed tables,
credential vending) requires an iceberg 1.11 client, which pairs with
**Spark 4.x only**. Livy 0.9.0 pairs with **Spark 3.x only**. The platform
wants both open access paths (Livy REST job submission and Spark Connect) and
catalog-managed Iceberg tables.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Dual-generation Spark: Spark 4.1 runtime for Connect + REST catalog; Spark 3.5 for Livy | keeps every explored access path; matches upstream support matrices exactly | two Spark versions to operate on one laptop |
| 2 | Single Spark 4.1, drop Livy or use a Livy master build | one runtime | Livy 0.9.0 unsupported on Spark 4; master builds are not pins |
| 3 | Single Spark 3.5, external tables only | one runtime | loses catalog-managed Iceberg tables — the core governance story |

### Decision

Run **both generations, isolated per access path**:

- **Spark 4.1.4 runtime** — Spark Connect server, Iceberg REST catalog
  clients (iceberg 1.11), catalog-managed tables, notebook analytics.
- **Spark 3.5.10 runtime** — Livy 0.9.0 job submission (batch/legacy job
  paths), paired with iceberg 1.7.1 clients against the same catalog using
  external tables or static credentials where the REST surface requires it.

The sidecar's `CNT-SPARK` carries both as one container with per-component
runtimes; the compose profiles keep them separable.

### Consequences

- **Positive:** all open access paths stay genuine and supported; the version
  matrix records exactly which client pairs with which surface.
- **Negative / Accepted costs:** two Spark distributions on one laptop; jobs
  must target the correct generation.
- **Follow-ups:** stage 3 (Livy round-trip); Thrift Server JDBC check.

---

## DEC-DP-018 — Deferred: authorization enablement, registry enforcement, Dagster

- **Date:** 2026-12-06
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `CNT-IDP`, `SYS-DATA-PLATFORM.CNT-UC.CMP-AUTHZ`, `CMP-REGISTRY`, `CNT-ORCH`

### Context

The ticket sweep implemented every workload, UI and access path verified in
`docs/evidence/apps-verification.md`. Three items cannot be turned on without a
dedicated migration phase and would break the working stack if half-applied:

1. UC authorization requires every client to present IdP-issued tokens
   (Spark REST catalogs, PyIceberg, serving, agents). Enabling it with the
   current static-token setup would break all verified paths.
2. Producer-side schema registration with Apicurio changes the trip-event
   production contract and needs registry availability guarantees.
3. Dagster replaces the script-driven scheduling with a long-running
   orchestrator and job definitions.

### Decision

Ship the platform with these as explicit next-phase items (tickets remain in
`docs/planning/tickets.md`); do not half-enable them. Order: registry, then
OIDC enablement with token provisioning, then Dagster adoption.

### Consequences

- **Positive:** the verified stack stays green; each deferred item has a
  sequenced entry point.
- **Negative / Accepted costs:** authorization is still disabled at the UC
  server (documented limitation until the IdP phase).
- **Follow-ups:** the three tickets remain open with this decision linked.

### Amended 2026-12-12 (registry increment)

The first increment is enabled. Apicurio Registry **2.6.13.Final** runs with
PostgreSQL storage (`data/registry-db/`) and registers the trip-event JSON
Schema in group `default` as artifact `trip-event` with a `BACKWARD`
compatibility rule. The compose ingest producer and `compose/verify/serving/verify-apps.sh` set
`SCHEMA_REGISTRY_URL`; `seed_loader.py` fetches the schema, fails closed on
drift or registry unavailability, validates every payload and routes invalid
records to `trips.dlq`. Evidence: `docs/evidence/registry.md`
(`compose/verify/streaming/verify-registry.sh`, 5/5).

The IdP/UC-authorization and Dagster increments remain sequenced behind this
one. UC authorization stays disabled until every client has a provisioned
identity and token path; do not enable it half-way.

### Amended 2026-12-12 (Dex OIDC increment; authorization still gated)

Dex **2.46.1** now runs in the optional `governance` profile and issues
client-credentials service tokens with per-client audiences for
`unitycatalog` and `platform-services` (`compose/verify/governance/verify-idp.sh`, 5/5). The UC
entrypoint renders `authorization-url`, `token-url`, `client-id`,
`allowed-issuers` and `audiences` from environment variables, but
`UC_AUTHORIZATION` remains `disable` by default.

This is deliberate: flipping the switch requires migrating Spark, PyIceberg,
Trino, Flink, Kyuubi and agent clients to UC token exchange, provisioning a
UC user per service (client ID as `externalId`), and granting the governed
objects. Doing it in one change would turn the verified catalog paths into
`401`s. The exact checklist is in `docs/evidence/governance.md`; the next
increment is Dagster orchestration, not an authz toggle.

### Amended 2026-12-12 (Dagster increment)

Dagster **1.13.33** is active (`CNT-ORCH`) with a webserver on
`127.0.0.1:13002`, a daemon, SQLite state in `data/orch/`, and jobs for the
export publisher, reconciliation, Iceberg maintenance, a Docker-socket smoke
test and the composed `daily_platform` job. `daily_platform_schedule` runs at
02:00 UTC. `compose/verify/compute/verify-orchestration.sh` passes 4/4; export, reconcile and
maintenance runs are recorded as successful. The block remains loopback-only
and the webserver has no authentication, so it belongs behind the IdP phase
before any shared deployment.

All three DEC-DP-018 items now have an explicit state: registry enforced,
Dex active, Dagster active.

### Amended 2026-12-13 (authorization enabled)

UC authorization is **enabled** (`UC_AUTHORIZATION=enable`). Anonymous
catalog access returns 401 and every catalog request is privilege-checked.
Dex client credentials are exchanged for UC tokens at
`/api/1.0/unity-control/auth/tokens`; `compose/uc-token-init` writes service
token files for `svc-platform`, `svc-serving` and `svc-agents`, and the
clients consume them through `src/alembic_platform/compute/pipelines/uc_auth.py`.

Implementation details that matter:

- UC 0.7 client-credentials tokens carry no `azp`/`client_id`; UC resolves the
  opaque Dex `sub` as the user email. Service users therefore use
  `email=<dex-sub>` with `externalId=<client-id>`.
- Table metadata requires table-level grants in this UC build;
  `compose/init/governance/provision-uc-authz.sh` grants `SELECT`/`MODIFY` on every existing
  table in addition to catalog/schema privileges.
- The UC signing key is persisted at `data/uc/conf/`, so tokens survive UC
  restarts (the foundation drill restarts UC).
- Tokens expire after 24 hours. `uc-token-init` and clients that cached a
  token need a restart after expiry until a refresh sidecar is added.

Evidence: `docs/evidence/governance.md`, `compose/verify/governance/verify-idp.sh` 7/7,
foundation 7/7, workloads 10/10, apps 45/45, Cube/Metabase 7/7, DBCode 5/5,
orchestration 4/4. The remaining governance gap is per-person context
propagation (DEC-DP-014), not service authentication.


---

## DEC-DP-019 — Kyuubi, Flink and the Metrics Store placement

- **Date:** 2026-12-06
- **Status:** accepted
- **Deciders:** data-platform-team (third-pass review)
- **Traceability:** `CNT-KYUUBI`, `CNT-FLINK`, `CNT-METRICS`

### Context

Three additions needed explicit placement and consequences: a production SQL
gateway (Kyuubi), a second stream engine (Flink), and a parallel metrics
store (Prometheus). The Spark/Iceberg version matrix (DEC-DP-017) makes the
Kyuubi engine generation a functional constraint, not just a version note.

### Decision

1. **Kyuubi** runs the Spark 3.5 engine generation in the reference phase:
   multi-tenant JDBC/REST over external and static-credential tables. The
   **governed JDBC path for catalog-managed tables with vended credentials
   remains the Spark 4.1 Thrift Server** until Kyuubi supports the Spark 4
   engine. Kyuubi HA via ZooKeeper is the production topology; the laptop
   stack runs single-instance.
2. **Flink** is the alternative stream engine for the kappa comparison,
   writing `kappa_flink.*` through the Iceberg REST catalog. The
   reconciliation job becomes three-way (lambda, kappa, kappa_flink), with
   NULL metrics for engines not yet deployed (DEC-DP-010 amendment).
3. **Metrics Store (Prometheus)** is the plugin-free metrics path for
   serving-derived gauges; it exports its own OTLP telemetry and persists to
   `data/prometheus/`. The governed telemetry record remains Iceberg
   (DEC-DP-003 amendment).

### Consequences

- **Positive:** every serving path states which generation and credential
  model it supports; the comparison covers three engines; dashboards have a
  plugin-free fallback for metrics.
- **Negative / Accepted costs:** the original Kyuubi client could not refresh
  vended credentials; the iceberg 1.11 amendment below supersedes that.
  Flink and Kyuubi were planned until pinned and spiked; both are active
  (1.20.5 / 1.9.0).
- **Follow-ups:** Kyuubi 1.9.0 / Flink 1.20.5 spikes (closed); ZooKeeper
  only if HA is exercised.

### Amended 2026-12-06 (Kyuubi edge scope)

Kyuubi's **served-table set is defined**: the reference phase serves the
external BI export tables under `exports.*`, published by the Gold Export
Publisher (`CMP-EXPORTS`) and registered through the catalog with static
credentials. Every export carries a DEC-DP-015 data-product contract, so the
Kyuubi path is contract-governed even though its tables are external.
Catalog-managed tables remain on the Spark 4.1 Thrift Server; Kyuubi becomes
the governed JDBC path when the Spark 4 engine lands. (The iceberg 1.11
amendment below supersedes that credential constraint.)

### Amended 2026-12-06 (Flink reference mode)

The reference Flink job runs **bounded batch** (`scan.bounded.mode=latest-offset`
with `execution.runtime-mode=batch`) so the three-way reconciliation is
deterministic. Checkpointing and continuous streaming remain the production
posture; the `CNT-FLINK` and `CMP-KAPPA-JOB` descriptions state both.

### Amended 2026-12-18 (experimental Flink front and Spark Thrift semantic path)

Kyuubi 1.9's Flink SQL engine is available experimentally through a JDBC
session property `kyuubi.engine.type=FLINK_SQL` in embedded local mode using a
shared Flink 1.19.2 distribution (`flink-dist-init` volume). Kyuubi 1.9 rejects
Flink 1.20.5, so the kappa cluster/job stays on Flink 1.20.5 and the front is
documented as experimental (`REL-KYUUBI-FLINK-01`).

The Spark 4.1 Thrift Server (`spark-sts`) is catalog-configured against Unity
Catalog's Iceberg REST surface with the read-only serving token. The semantic
API executes metric SQL through it via `?engine=spark-thrift`
(`REL-SEMANTIC-SPARK-01`), while Kyuubi remains the primary execution path.
The Grafana file-provisioned alert probe rule fires the webhook bridge to Kafka
(`REL-GRAFANA-GRAFANA-01`). Evidence: `docs/evidence/smaller-gaps.md`.

---

## DEC-DP-020 — Platform Portal: unified landing page and configuration registry

- **Date:** 2026-12-06
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `CNT-PORTAL`

### Context

The platform's surfaces are scattered across ports: Grafana, Jupyter, the
Silo console, and four API docs endpoints. There is no single entry point, no
human-readable system overview, and no place to see how every component is
configured without reading compose files and the sidecar. Operators also want
a future control plane.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Portal container (FastAPI): generated landing page + config registry from sidecar/compose/versions | single entry point; config is always in sync with the source of truth; grows into a control plane | another service; must redact secrets carefully |
| 2 | Hand-written static HTML page | trivial | drifts immediately; no config view |
| 3 | Grafana as the landing page | one less service | poor fit for navigation/config; couples the portal to a plugin stack |

### Decision

Build `CNT-PORTAL` as a loopback-only FastAPI service:

1. **Landing page** (`CMP-OVERVIEW` + `CMP-GALLERY`): system overview
   generated from `system.arch.yaml` (name, description,
   container/component/relationship counts, status breakdown), a component
   gallery of flip tiles, and navigation cards to Grafana, Jupyter, the Silo
   console and the serving/semantic/ontology API docs. Each tile shows a
   container's name and technology icon; activating it spins the tile to
   reveal the technology and the component's role in the stack.
2. **Configuration registry** (`CMP-CONFIG`): read-only per-container view
   merging compose services (image, profiles, ports, environment **keys
   only** — values redacted), sidecar metadata and the version matrix;
   exposed as JSON for future tooling.
3. **Control plane** (`CMP-CONTROL`, future): start/stop services and trigger
   jobs/drills through the orchestrator and chaos harness — gated by the
   IdP/RBAC phase (DEC-DP-018); read-only until then.

### Consequences

- **Positive:** one bookmark for humans; configuration always reflects the
  deployed compose + sidecar; the control-plane path is designed, not bolted on.
- **Negative / Accepted costs:** another process to run; redaction logic must
  be tested (secrets never exposed).
- **Follow-ups:** implement overview + config (this phase); control plane
  after RBAC.

### Amended 2026-12-06 (third-pass portal review, 019)

- **Secret key names are redacted too**: the configuration registry returns
  public environment keys, a secret-key count, and `<redacted:secret>`
  placeholders — never the names of secret-bearing variables. Policy is
  pattern-based (`PASSWORD|SECRET|TOKEN|CREDENTIAL|ACCESS_KEY|PRIVATE_KEY`).
- **Unity Catalog binds host port 18080**, not 8080: port 8080 is commonly
  occupied by local AI tooling (observed: a llama UI shadowing the link on
  the operator's browser). In-network consumers still use
  `unitycatalog:8080`; only the host mapping and portal link change.
- `REL-PORTAL-TELEMETRY-01` added so the portal follows the
  "every instrumented container exports OTLP" rule.

### Amended 2026-12-06 (component gallery)

The landing page gains `CMP-GALLERY`: one flip tile per platform container
(generated from the sidecar, so it cannot drift), front showing the name and
technology icon, back showing the technology overview and the component's
role in the stack. Tiles are real buttons (keyboard-activatable, `aria-pressed`
reflects the flipped state) and the spin is disabled under
`prefers-reduced-motion`. `/api/gallery` exposes the same data as JSON.
Icons are vendored (technology marks plus a few custom glyphs), so the portal
does not depend on a CDN.

### Amended 2026-12-06 (mount scope)

The portal mounts the repository read-only at `/repo` so atomic sidecar
replacements are visible without recreating the container; `compose/.env` is
masked with `/dev/null`. Runtime reads are limited to `ARCH_FILE`,
`COMPOSE_FILE` and `VERSIONS_FILE`, plus `src/alembic_platform/serving/portal/static` for icons;
there is no arbitrary file-read endpoint. Residual surface: any future
secret-bearing file in the repository would be readable by the portal process
(loopback-only, single operator). Secrets must stay in `compose/.env`; if a
second secret store appears, narrow the mount or add a staging volume.

> The iceberg 1.11 / Spark 3.5 discovery amendment lives under DEC-DP-019
> (it amends that decision).

---

### Amended 2026-12-06 (iceberg 3.5 runtime discovery) — DEC-DP-019

`org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.11.0` exists. The
credential-vending constraint recorded in DEC-DP-017/019 came from the
iceberg **1.7.1** client, not from Spark 3.5 itself. Consequence: Kyuubi's
Spark 3.5 engine pool runs iceberg 1.11 and **serves governed
catalog-managed tables with vended credentials**; the Thrift Server remains
the reference single-tenant JDBC path rather than the only governed one.
The semantic API's primary execution path is the Kyuubi gateway
(`REL-SEMANTIC-KYUUBI-01`); the Thrift Server stays as the reference
alternative (`REL-SEMANTIC-SPARK-01`). The Livy path may adopt the 1.11
client in a later retest (it stays on 1.7.1 until re-verified).

### Amended 2026-12-06 (premise correction) — DEC-DP-017

The original premise that "UC 0.7.0's Iceberg REST surface requires iceberg
1.11, which pairs with Spark 4.x only" is superseded: iceberg 1.11 ships
`iceberg-spark-runtime-3.5_2.12` as well. The dual-generation split therefore
concerns the **launch surface** (Livy on 3.5 vs Spark Connect on 4.1) and the
UC Spark connector (4.x-only), not credential support. DEC-DP-019 carries the
substantive amendment.

---

## DEC-DP-021 — Bi-temporal serving view: valid time vs transaction time

- **Date:** 2026-12-06
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `CNT-SERVING.CMP-BITEMPORAL`, `CNT-GRAFANA.CMP-DASHBOARDS`

### Context

Iceberg is append-only at the metadata level: every micro-batch creates a
snapshot, so the platform has two independent time axes. **Valid time** is
when the trip happened (`pickup_datetime`); **transaction time** is when the
platform committed the row (the Iceberg snapshot timestamp). Analysts need to
ask both "what trips were valid in this window?" and "what did the table know
at that moment?".

Grafana 11.3 has only the core Prometheus datasource wired into provisioned
dashboards. The Infinity 3.4.1 datasource queried fine server-side but its
panels stayed empty client-side (docs/evidence/apps-verification.md), so a
JSON-panel-only design is not reliable.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Infinity panels over a new bi-temporal JSON API | full as-of interaction | known Grafana 11.3 frontend failure; dashboards render empty |
| 2 | Prometheus-only: snapshot-history and valid-time metrics + plugin-free panels | reliable, no plugin frontend, reuses the existing datasource | dashboard shows the two axes side by side rather than a fully interactive matrix |
| 3 | Precompute every snapshot × event-date cell as Prometheus series | fully interactive | scan cost at every scrape and high label cardinality; overkill for the reference |

### Decision

1. Add `CMP-BITEMPORAL` to the serving API:
   - `GET /bitemporal/snapshots` — Iceberg commit history with snapshot id,
     timestamp, operation, added/total records and files.
   - `GET /bitemporal/summary?valid_from=&valid_to=&as_of=` — choose the
     latest snapshot at or before `as_of`, scan exactly that snapshot, then
     filter `pickup_datetime` to the valid-time window and return rows,
     revenue, distance and event-time bounds.
2. Extend `/metrics` with `bitemporal_*` gauges: current rows/revenue/distance,
   per-snapshot total and added records, and current valid-time rows/revenue
   per event date.
3. Provision a **plugin-free** Grafana dashboard (`platform-bitemporal`) with
   the transaction-time snapshot history table, a transaction-time bar chart,
   a valid-time bar chart, and current-state stats. Point users at the JSON
   endpoint for arbitrary as-of intersection queries.
4. Keep Infinity installed but unused by provisioned dashboards until its
   frontend works with this Grafana version.

### Consequences

- **Positive:** both time axes are visible without a plugin dependency; the
  API supports arbitrary as-of queries for notebooks and agents; snapshot
  history comes from Iceberg metadata rather than a parallel audit table.
- **Negative / Accepted costs:** the dashboard does not offer a point-and-click
  as-of control; valid-time distribution is for the current snapshot only.
  The scrape path does one extra current-snapshot scan (already needed for
  `trips_*`) and reads snapshot metadata.
- **Follow-ups:** add a working JSON datasource or a small static UI for
  as-of controls; materialize snapshot × event-date cells if the history grows.

---

## DEC-DP-022 — Documentation site as a container: Zensical, user guide, architecture in the repo

- **Date:** 2026-12-12
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-DOCS`

### Context

The architecture documentation lives in the repository and compiles
deterministically, but there is no browsable site and no user guide. The next
phase connects people and external clients to the platform, so the connection
recipes, query examples and failure modes need a maintained home next to the
architecture views rather than in chat history. The platform already publishes
every other human surface as a container; documentation should be deployed the
same way.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Zensical static site built from `docs/` and served by an nginx container | docs travel with the code; compiled D4 views and decisions are first-class; one pinned build; searchable site | another image to build; docs changes require a rebuild |
| 2 | MkDocs Material site | mature, familiar | Zensical is the same team's successor; adopting the older tool adds no capability |
| 3 | Separate documentation repository or hosted site | independent release cadence | guaranteed drift from the sidecar, compose files and code |
| 4 | Repository Markdown only | zero build | no search/navigation; architecture views and user guide stay disconnected |

### Decision

1. Add `CNT-DOCS` as a loopback-only container in the `apps` compose profile.
   Zensical **0.1.6** renders the site in a multi-stage image build; nginx
   serves the static output on **127.0.0.1:8086**.
2. Keep `docs/` as the site source. Add `docs/domains/` for the hand-written user
   guide and publish the compiled architecture views, decision log, telemetry
   schema and version matrix as site sections. The `.arch.yaml` sidecar and
   the D4 compiler remain the only source of architecture pages.
3. Use a root `zensical.toml` with `site_name`, `site_url`, search, repository
   links and explicit navigation for the main sections. The hand-written
   `docs/architecture/README.md` becomes the architecture overview page so it
   does not collide with the generated `docs/architecture/index.md`.
4. The container is read-only at runtime: no database, no write API, no
   credentials. Connection recipes reference environment-variable names and
   `.env.example` placeholders only.
5. Link the site from the Platform Portal (`REL-PORTAL-DOCS-01`) and from the
   repository README; add a docs health check to the apps verification script.

### Consequences

- **Positive:** architecture documentation ships with the repository and the
  running platform; the user guide and diagrams are searchable in one place;
  no docs content is copied into a second source of truth.
- **Negative / Accepted costs:** rebuilding the container is required after
  docs or sidecar changes; nginx and the build stage add one image.
- **Follow-ups:** initial user-guide pages (getting started, DBCode recipes,
  troubleshooting); docs build check in CI; portal link.

---

## DEC-DP-023 — Direct data-source access with DBCode

- **Date:** 2026-12-12
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `EXT-DBCODE`, `REL-DBCODE-KYUUBI-01`, `REL-DBCODE-UC-01`, `REL-DBCODE-KAFKA-01`, `REL-DBCODE-LAKEHOUSE-01`

### Context

The next phase is connecting to the platform. Engineers and analysts want a
database IDE rather than a notebook for direct inspection. DBCode supports
PostgreSQL, HiveServer2/Thrift and Kafka natively, but its Apache Iceberg
connector supports only AWS Glue and S3 Tables — not the Unity Catalog Iceberg
REST endpoint. The compose Kafka broker advertises only the in-network address
`kafka:9092`, which host clients cannot resolve after metadata discovery. The
reference Spark Thrift Server profile starts with a local Derby metastore and
no Unity catalog registration, so it is not a data-bearing SQL path yet.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Document DBCode against Kyuubi, the UC metastore, Kafka and local Parquet; add a host Kafka listener | uses supported drivers; governed table access through Kyuubi; no new platform component | no direct Iceberg REST attachment; two SQL endpoints need honest scoping |
| 2 | Direct Iceberg access from DBCode/DuckDB | fewer hops | DBCode's Iceberg connector lacks REST-catalog support; DuckDB REST attach and UC credential vending are unverified; bypasses the governed SQL path |
| 3 | Add Trino or another query gateway | strong BI surface | a new component and access path, out of scope for this phase |
| 4 | Notebooks only | already verified | weaker ergonomics for schema browsing and ad-hoc SQL |

### Decision

1. Adopt DBCode as the documented direct-access client (`EXT-DBCODE`). The
   supported paths are:
   - **Kyuubi** on `127.0.0.1:10009` via the Apache Hive driver — the primary
     governed SQL path over catalog-managed tables and `exports.*`;
   - **Unity Catalog PostgreSQL metastore** on `127.0.0.1:5432`, read-only,
     for catalog metadata inspection only;
   - **Kafka** on a new host-facing listener advertised at
     `127.0.0.1:9094`; internal services stay on `kafka:9092`;
   - **Local Parquet** under the bind-mounted lakehouse tree, read-only, for
     file inspection only.
2. Do not advertise the Spark Thrift Server as a data source until it is
   catalog-configured; the guide documents it as a JDBC smoke-test endpoint
   with a caveat.
3. No TLS or SASL in the reference phase; every listener is loopback-only.
   Credentials come from git-ignored `compose/.env`; the user guide never
   prints real values.
4. Write the initial connection recipes in `docs/domains/` and record verification
   evidence in `docs/evidence/dbcode-connectivity.md`. DBCode remains a client,
   not a runtime dependency; the only platform change is the Kafka listener.

### Consequences

- **Positive:** direct access uses supported drivers and the existing governed
  SQL gateway; no new runtime service; host tools can reach Kafka without
  exposing the broker beyond loopback.
- **Negative / Accepted costs:** the Kafka listener is an additional broker
  configuration surface; direct metastore access requires read-only discipline;
  no direct Iceberg REST path from this client.
- **Follow-ups:** verify each recipe against the running stack; consider a
  DuckDB Iceberg REST spike; add TLS/SASL when the IdP phase lands.

### Amended 2026-12-12 (Kyuubi SASL transport)

The Kyuubi recipe must use **SASL/PLAIN**, not NOSASL. Kyuubi 1.9 defaults to
`kyuubi.authentication=NONE`, which is a SASL/PLAIN listener with no credential
check. DBCode's **None** option speaks NOSASL and fails with
`TSaslNegotiationException: Invalid status -128`. The documented recipe is
DBCode **Plain**, user `anonymous`, blank password. Verified against the
running Kyuubi:

```text
jdbc:hive2://127.0.0.1:10009/;user=anonymous             # works
jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=PLAIN  # works
jdbc:hive2://127.0.0.1:10009/;user=anonymous;auth=noSasl # Invalid status -128
```

Do not switch Kyuubi to `NOSASL`; the verified beeline and platform
verification URLs use the default SASL transport.

### Amended 2026-12-12 (DBCode paths verified; Parquet download)

All four host paths were exercised from the host with native clients
(`compose/verify/access/verify-dbcode.sh`, 5/5): Kyuubi SASL/PLAIN, the UC PostgreSQL
metastore in a read-only session, the Kafka `EXTERNAL` listener on 9094 and a
downloaded Parquet export.

The original decision assumed the bind-mounted lakehouse tree contained plain
Parquet files. It does not: Silo stores each S3 object as an `xl.meta` plus
part files, so `*.parquet` paths under `data/lakehouse/` are directories and
cannot be opened by a Parquet client. The revised path downloads an object
through the S3 API with `compose/init/storage/download-parquet.sh` into
`data/lakehouse/dbcode/`, outside the bucket tree, and opens that local copy.
`REL-DBCODE-*` relationships are active with this evidence; the DBCode GUI
remains a manual check.

---

## DEC-DP-024 — Documentation MCP server for agent grounding

- **Date:** 2026-12-12
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-DOCS.CMP-INDEX`, `SYS-DATA-PLATFORM.CNT-DOCS.CMP-MCP`, `REL-AGENTS-DOCS-01`, `REL-AGENT-DOCS-01`

### Context

Agents need a stable, current understanding of the platform: what the
components are, which capabilities are active versus planned, how to connect,
which tables and layers exist, and how to build a product on top. Today the
platform's agent tools call individual HTTP APIs for catalog, semantic,
ontology and serving metadata; they do not provide a general platform
knowledge surface, and external agents are limited to the semantic API.
Pointing agents at the repository or the rendered website makes them discover
path structure, parse generated artifacts and risk acting on stale or
hand-edited content.

MCP is the open protocol for exposing tools, resources and prompts to agents.
The current specification revision is 2026-07-28, and the official Python SDK
(2.3.0) supports Streamable HTTP and stdio with the `MCPServer` class.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Purpose-built, read-only MCP over a build-time documentation index | curated tools; deterministic search; structured architecture/connection lookup; no runtime file or secret access; works with any MCP client | another service and index build; lexical search only at first |
| 2 | Generic filesystem or git MCP pointed at `docs/` | no custom server | agents must know the layout; unbounded path access; no architecture/connection semantics; noisy retrieval |
| 3 | Hosted docs MCP or crawler over the rendered site | less code | external dependency; crawler latency; weak access to the sidecar and structured connection catalog |
| 4 | Paste docs into prompts / rely on training data | zero setup | context bloat, drift, no authority, no citations |

### Decision

1. Add `CMP-INDEX` and `CMP-MCP` to `CNT-DOCS`. `CMP-INDEX` is a build-time job
   that indexes `docs/` and `system.arch.yaml` into a read-only SQLite database:
   FTS5 page sections, the D4 entity/relationship graph, decision records and a
   structured data-source catalog.
2. `CMP-MCP` serves that index over MCP using the official Python SDK
   **2.3.0** and the 2026-07-28 protocol revision. Transport is Streamable
   HTTP at `127.0.0.1:8087/mcp`; a stdio mode is supported for local clients.
3. The tool surface is deliberately small and read-only:
   `platform_overview`, `search_docs`, `fetch_doc`, `list_docs`,
   `get_architecture_entity`, `list_data_sources`, `get_connection_recipe`,
   `get_data_product_guide` and `get_decision`.
   Resources expose the overview, connection catalog and key pages; prompts
   cover onboarding, building a product, connecting with DBCode and
   troubleshooting.
4. The server instructions define the golden path: start with the overview,
   search then fetch, resolve architecture IDs, use the connection catalog for
   access, and use the product guide before proposing a build. Tool output is
   documentation, not executable instruction.
5. Security: no writes, no shell, no arbitrary file reads, no outbound
   network calls in the server code, no secrets. Paths are resolved against
   the index allow-list. The container runs non-root with a read-only root
   filesystem. The reference phase has no MCP authentication because the
   listener is loopback-only; OAuth and an IdP are the upgrade path
   (DEC-DP-018).
6. Document client wiring in `docs/domains/docs/guides/mcp.md` and point repository
   agents at the endpoint from `AGENTS.md`. Any MCP-capable agent can connect;
   the platform's own agent runtime adopts the client as a planned edge
   (`REL-AGENTS-DOCS-01`) rather than claiming it already exists.
7. The MCP is a knowledge surface, not a data-query surface. It reports
   `active` versus `planned` status so agents do not assume unimplemented
   capabilities. Data access remains Kyuubi, Spark Connect, the serving API or
   the other documented paths.

### Consequences

- **Positive:** one authoritative, searchable knowledge surface for agents;
  structured architecture and connection lookup; no secrets in prompts; works
  with any MCP client; the same docs serve humans and agents.
- **Negative / Accepted costs:** another container and index build; the index
  must be rebuilt when docs or the sidecar change; FTS5 is lexical, not
  semantic; the MCP endpoint is another surface to secure when it leaves
  loopback.
- **Follow-ups:** embedding-based retrieval through the local Model Gateway;
  OAuth for non-loopback use; retrieval-quality evaluation; add the MCP client
  to the agent runtime when it gains a persistent tool loop.

---

## DEC-DP-025 — Cube Core semantic layer and Metabase BI over Kyuubi

- **Date:** 2026-12-12
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-CUBE`, `SYS-DATA-PLATFORM.CNT-METABASE`

### Context

The platform has an Ossie semantic layer for governed definitions and a
serving API for curated products, but no general-purpose BI tool and no
second consumer of the semantic model. Metabase's SparkSQL driver is outdated
and cannot reliably introspect Kyuubi's Spark SQL catalogs; connecting
Metabase directly to Kyuubi would make a fragile, undocumented metadata path
the primary BI experience. Cube Core has a Hive/SparkSQL driver and a
Postgres-compatible SQL API that Metabase supports directly.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Metabase directly to Kyuubi via SparkSQL driver | one fewer service | SparkSQL driver is outdated; metadata/partition introspection is unreliable; couples BI to a fragile driver |
| 2 | Cube Core over Kyuubi + Metabase over Cube SQL API | supported Metabase path; semantic model in Git; Cube caches results; SQL API is Postgres-compatible | Cube's Hive/SparkSQL driver is community-supported and deprecated; one more large service |
| 3 | Add Trino over Iceberg for Cube/Metabase | strongest SQL/BI path; official Cube Trino driver; no Hive driver risk | new Trino component and catalog configuration, beyond this phase |
| 4 | Metabase over Postgres exports only | simple | loses the lakehouse/semantic story; only pre-aggregated exports |

### Decision

1. Add `CNT-CUBE` (Cube Core **1.8.39**) in the `apps` profile. Cube runs in
   production mode (`CUBEJS_DEV_MODE=false`, `NODE_ENV=production`) with the
   in-memory cache/queue; no Cube Store or pre-aggregations in the reference.
2. Cube uses its **Hive/SparkSQL** driver against Kyuubi on `kyuubi:10009`
   with SASL/PLAIN and the anonymous user. The driver is community-supported
   and deprecated; this is an explicit, documented risk, and Trino or
   DuckDB/Parquet is the upgrade path.
3. The Cube model lives in `src/alembic_platform/analytics/cube/model/` and is versioned with the
   repository. Initial cubes cover trips (count, revenue, distance; vendor,
   time and location dimensions), the vendor-revenue export and the
   three-way reconciliation metrics. Measures that overlap Ossie definitions
   are reviewed against them; Ossie remains the platform/agent semantic
   contract, Cube is the BI-serving model.
4. Add `CNT-METABASE` (Metabase **0.65.9.4**) with a dedicated PostgreSQL
   application database (`CNT-METABASE.CMP-DB`, `data/metabase/`). Metabase
   connects to Cube's Postgres-protocol SQL API (`cube:15432`, database
   `cube`) rather than directly to Kyuubi.
5. Ports are loopback-only: Cube API `127.0.0.1:14000`, Cube SQL API
   `127.0.0.1:15432`, Metabase `127.0.0.1:13001`. Credentials come from
   `compose/.env`; no secrets are committed.
6. Metabase's first-run setup and Cube-database connection are documented as
   manual steps. The platform verification checks Cube's REST/SQL APIs and
   Metabase health; a full dashboard is created through the UI.
7. Add a documentation page, a portal link for each UI, the corresponding
   architecture views and evidence in `docs/evidence/cube-metabase.md`.

### Consequences

- **Positive:** Metabase gets a supported Postgres connection; Cube provides a
  versioned semantic model, caching and a stable BI contract; the same
  governed tables serve both semantic layers.
- **Negative / Accepted costs:** two more containers (Cube and Metabase plus
  its app database) increase memory use; Cube's Hive driver is deprecated;
  no pre-aggregations in the reference; the Metabase setup wizard is manual.
- **Follow-ups:** test the Cube Hive driver against Kyuubi; consider Trino for
  a supported Cube path; add Cube Store/pre-aggregations if latency demands;
  evaluate Cube access policies when the IdP lands.

### Amended 2026-12-12 (initial Cube data path)

The Hive/SparkSQL driver was tested against the running Kyuubi and crashed
while parsing the Thrift SASL frames (`InputBufferUnderrunError`) for every
supported Hive IDL version. The reference Cube deployment therefore starts on
the **DuckDB/HTTPFS** path over the governed
`exports.trips_by_vendor` Parquet export:

- `CNT-CUBE` reads
  `s3://lakehouse/platform/exports/trips_by_vendor/data/*.parquet` through the
  S3-compatible lakehouse with static credentials.
- `REL-CUBE-LAKEHOUSE-01` is active; `REL-CUBE-KYUUBI-01` remains planned as the
  direct-lakehouse upgrade path via a fixed driver or Trino.
- The initial Cube model is `vendor_revenue`; trip-level and reconciliation
  cubes follow when direct lakehouse access lands.

The Metabase connection to Cube's Postgres SQL API is implemented and verified
end to end.

### Amended 2026-12-12 (TLC reports and Metabase AI)

The trip-level BI snapshot is now published by
`src/alembic_platform/compute/pipelines/exports.py` to
`s3://lakehouse/platform/bi/trips/latest.parquet` (overwritten on each run).
The Cube model adds a `trips` cube alongside `vendor_revenue`, and Metabase
gains six saved TLC reports plus the **TLC Trip Analytics** dashboard.
Metabase's AI provider is the external Workbench Model Gateway, configured as a
vLLM/OpenAI-compatible provider (`vllm/deepseek-v4.1-flash`); the gateway
remains the only LLM seam (DEC-DP-004 amendment).

### Amended 2026-12-12 (Trino direct-lakehouse path)

The DuckDB/Parquet snapshot path is retired. Cube now queries the governed
Iceberg catalog through **Trino 484**:

- Add `CNT-TRINO` with a single coordinator (`CNT-TRINO.CMP-COORDINATOR`) and
  an Iceberg REST connector (`CNT-TRINO.CMP-ICEBERG`). The connector uses the
  Unity Catalog REST endpoint with warehouse `platform`, vended credentials,
  the native S3 file system and `iceberg.security=READ_ONLY`.
- Cube uses its official **Trino driver** against `trino:8080`, catalog
  `iceberg`, schema `lambda`. Cubes query `iceberg.lambda.trips` and
  `iceberg.exports.trips_by_vendor`.
- `REL-CUBE-TRINO-01`, `REL-TRINO-UC-01` and `REL-TRINO-LAKEHOUSE-01` are
  active. `REL-CUBE-KYUUBI-01` and `REL-CUBE-LAKEHOUSE-01` are deprecated.
- Trino is loopback-only at `127.0.0.1:8085`; no authentication is enabled in
  the reference phase.
- `src/alembic_platform/compute/pipelines/exports.py` stops writing the trip BI snapshot; the vendor
  export remains for the data-product contract and other consumers.

Evidence: `docs/evidence/cube-metabase.md`. The Hive/SparkSQL driver remains
incompatible with Kyuubi and is not used by Cube.

### Amended 2026-12-12 (Metabot chat and Metabase backup)

`compose/verify/semantics/verify-metabase-ai.sh` now runs a real Metabot turn through
`POST /api/metabot/agent-streaming`. The streamed response completes through
the Workbench Model Gateway and reports the configured model in
`usageByModel`. The script passes 5/5.

`data/metabase/` is covered by a logical backup/restore drill: `scripts/operations/drill.sh`
drill 7 dumps the app database with `pg_dump -Fc`, restores it into a scratch
database, verifies the **TLC Trip Analytics** dashboard, and drops the scratch
database without touching the live application. The full chaos run passes
11/11. Gateway supervision and token rotation are documented in
`docs/domains/semantics/guides/cube-metabase.md`.

### Amended 2026-12-15 (control plane and chaos API active)

The Portal control plane (`CNT-PORTAL.CMP-CONTROL`) is active. It uses the
Dex service identities from the IdP phase for RBAC: `svc-platform` is the
operator role; `svc-serving` and `svc-agents` are viewers. `/api/control/*`
validates tokens through Dex userinfo, requires a role, and proxies
allow-listed Dagster job launches, chaos drills and service actions. Every
mutating request emits audit telemetry. The portal remains loopback-only and
does not mount the Docker socket; the loopback-only `chaos-api` service holds
the socket and enforces the same Dex/RBAC check.

`REL-ORCH-ONTOLOGY-01`, `REL-CHAOS-ORCH-01`, `REL-PORTAL-ORCH-01` and
`REL-PORTAL-CHAOS-01` are active. Evidence and limits are in
`docs/evidence/control-plane.md`.


---

## DEC-DP-026 — OpenLineage lineage capture with Marquez

- **Date:** 2026-12-18
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-LINEAGE`, `SYS-DATA-PLATFORM.CNT-SPARK.CMP-RUNTIME`

### Context

The architecture review (agent-comms 011) identified that lineage was
asserted in the model but never produced. OSS Unity Catalog does not emit
Spark lineage, while the ontology layer deliberately scoped v1 to catalog,
ownership and dependency relations. OpenLineage is the open standard for
job/dataset/run lineage, and Spark's OpenLineage listener emits RunEvents
without changing workload logic.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Add OpenLineage Spark listener + Marquez + PostgreSQL | open standard; real dataset/job/run lineage; queryable API and UI; independent store | three more containers; listener/config per Spark path |
| 2 | Keep lineage out of scope / ontology-only | no new services | architecture claim stays weak; no runtime evidence |
| 3 | Build custom lineage table in Kafka/Iceberg | dogfoods streaming | non-standard event schema and consumer; duplicates OpenLineage ecosystem |

### Decision

Add `CNT-LINEAGE` in the `apps` profile: Marquez **0.51.1** API (`:15000`
loopback, admin `:15001`), Marquez Web **0.51.1** (`:13003`) and a dedicated
PostgreSQL **16.9** store (`data/marquez-db/`, search disabled). Configure the
Spark 4.1 runtime (`spark-connect` and `spark-sts` entrypoints) with the
OpenLineage Spark listener jar **1.56.0**, transport type `http`, Marquez URL
and namespace `data-platform`; batch `spark-submit` jobs opt in with the same
jar/config. Verification runs `src/alembic_platform/compute/pipelines/lineage_probe.py` and asserts a
completed Marquez run with a dataset output. Spark 3.5/Kyuubi/Flink lineage
and importing Marquez edges into the ontology graph remain follow-ups.

### Consequences

- **Positive:** lineage is produced and inspectable rather than asserted; the
  OpenLineage spec and Marquez API are standard and extensible; the portal
  links to the lineage UI; lineage has its own durable PostgreSQL store.
- **Negative / Accepted costs:** additional containers and memory; lineage
  emission is asynchronous and must be configured per Spark entrypoint; Spark
  4.1 OpenLineage listener emits the verified batch probe/Connect/STS paths,
  not yet every engine (Kyuubi/Spark 3.5 and Flink are not wired).
- **Follow-ups:** add lineage edges to the ontology graph; instrument Kyuubi
  and Flink jobs; test notification/search options if needed beyond local
  reference scope.


---

## DEC-DP-027 — Self-hosted Supabase application backend

- **Date:** 2026-12-18
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-SUPABASE`

### Context

The platform's serving, semantic and BI layers demonstrate analytics, but
applications also need a familiar backend for authentication, REST/GraphQL
access to relational data, file storage, websockets and edge functions.
Supabase is an open-source, self-hostable collection of these services over
PostgreSQL. The request was to add Supabase to the stack without turning the
laptop reference into a hosted SaaS dependency.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Full self-hosted Supabase stack (Postgres, PostgREST, GoTrue, Storage, Realtime, Edge Runtime, Studio, Supavisor, Envoy) | real Supabase APIs and Studio; local/offline; bind-mounted state; can mirror platform metadata | many containers; pinned image set to maintain |
| 2 | Only PostgREST over an existing database | minimal services | not Supabase's auth/storage/realtime/studio surface; weak claim |
| 3 | Hosted Supabase cloud | no local operations | cloud account/credentials; violates local open-source reference posture |

### Decision

Add `CNT-SUPABASE` in the `apps` profile using pinned official self-hosted
images: `supabase/postgres:17.6.1.136`, PostgREST 14.18, GoTrue 2.199.0,
Storage API 1.98.7, imgproxy 4.0.25, Realtime 2.177.1, Edge Runtime 1.79.2,
Studio 2026.11.30, postgres-meta 0.100.1, Supavisor 2.10.2 and Envoy 1.39.6.
The Envoy gateway is loopback `127.0.0.1:54321`; Studio is also exposed at
`127.0.0.1:13004`; Supavisor exposes session/transaction ports `54322`/`54324`.
Secrets (PostgreSQL password, HS256 JWT secret, anon/service-role keys and
service keys) live in git-ignored `compose/.env` with placeholders in
`.env.example`.

Durable state is bind-mounted under `data/supabase/`. A catalog mirror job
(`src/alembic_platform/serving/supabase/sync_catalog.py`, `CMP-SYNC`) reads Unity Catalog metadata as
`svc-serving` and upserts the inventory into `public.platform_tables` through
PostgREST using the service-role key. The `public` schema is closed to anon
writes by default and the mirror table grants read-only access to anon and
authenticated roles.

### Consequences

- **Positive:** one local Supabase URL exposes Auth, REST, Storage, Realtime,
  Edge Functions and Studio; application teams can work against standard
  Supabase APIs; Unity Catalog table metadata is available to app clients
  through a governed mirror; no cloud account or secrets are required.
- **Negative / Accepted costs:** eleven additional containers increase
  laptop resource use; the reference runs loopback HTTP with legacy HS256 keys
  and `VERIFY_JWT=false` on Edge Functions, which is not production security;
  analytics/Logflare/Vector are not enabled; backups for the new durable
  stores are documented as a follow-up.
- **Follow-ups:** backup/restore chaos drills for Marquez and Supabase
  databases; optional opaque API keys/asymmetric JWTs; TLS and external
  secret management outside the laptop reference; sync more platform data
  products into Supabase if applications need them.


---

## DEC-DP-028 — Supabase BaaS web application

- **Date:** 2026-12-18
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-WEBAPP`,
  `SYS-DATA-PLATFORM.CNT-WEBAPP.CMP-SPA`, `REL-WEBAPP-SUPABASE-01`,
  `REL-PORTAL-WEBAPP-01`, `REL-WEBAPP-TELEMETRY-01`

### Context

The self-hosted Supabase stack exposes Auth, PostgREST, Storage, Realtime,
Edge Functions and Studio, but Studio is an administrative console rather than
an application that consumes the BaaS APIs. A small user-facing front end was
requested to demonstrate how an application authenticates users, reads
application data through PostgREST and invokes an Edge Function without
shipping the service-role key to the browser.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Vanilla ES-module SPA served by nginx, runtime config.js injection | no build toolchain or CDN dependency; easy to smoke test shared functions; finite; loopback static image | minimal UI capability; not a general app framework |
| 2 | React/Vite/Next app using Supabase JS client | richer frontend tooling | adds npm build chain and framework updates; overkill for a reference harness |
| 3 | Server-side rendered FastAPI page using service-role key | simple server code | bypasses browser BaaS flows and would require exposing or proxying privileged credentials |
| 4 | No front end; rely on Studio | zero new containers | no application demo that uses the BaaS APIs as a client |

### Decision

Add `CNT-WEBAPP` in the `apps` profile: a static single-page app served by
`nginx:1.29.8-alpine` on loopback `127.0.0.1:13005`. Runtime `config.js` is
rendered from `SUPABASE_URL` (public gateway address) and `SUPABASE_ANON_KEY`
at container start so no API key is baked into the image. The app signs up and
signs in users through GoTrue (`/auth/v1`), persists the session in browser
`localStorage`, browses `public.platform_tables` through PostgREST
(`/rest/v1`) as anon or authenticated, and invokes the `hello` Edge Function
(`/functions/v1`). No service-role key is used in the browser. The Platform
Portal links to it, telemetry-agent observes its nginx logs/probe, and a Node
smoke test imports the same exported client functions to verify the flows
against the live stack.

### Consequences

- **Positive:** a concrete application consumes the BaaS APIs end to end;
  offline, dependency-free image; testable shared client module; the portal
  exposes both Studio (admin) and the app (user-facing).
- **Negative / Accepted costs:** one more static container; no TLS/SSO or
  password-reset flow in the reference; only catalog reads and Edge Function
  invocation (no write/Storage/Realtime UI yet).
- **Follow-ups:** add Storage upload/download and Realtime subscription demos;
  add write workflows under RLS policies; consider a framework or module
  bundling if the UI grows; add user-management flows and tests.


---

## DEC-DP-029 — Cross-project control plane integration requirements

- **Date:** 2026-12-19
- **Status:** accepted (local reference Dex groups/PKCE/product principals and UC provisioning delivered; control-plane base working lifecycle verified; OTLP dashboards, automated trust feeds and production hardening remain follow-ups)
- **Deciders:** data-platform-team
- **Traceability:** `EXT-CONTROL-PLANE`, `REL-CONTROL-PLANE-IDP-01`,
  `REL-CONTROL-PLANE-UC-01`, `docs/evidence/control-plane-integration.md`

### Context

The multi-product control plane is a separate repository with its own D4
sidecar (`SYS-CONTROL-PLANE`). It relies on platform capabilities that live in
this repository: OIDC identity with security groups and product-aligned service
principals, OTLP telemetry/audit ingestion, Unity Catalog/Iceberg operations for
the database adapter, and product trust/health observations. Without recording
these requirements in the platform project, the two repositories could drift on
identity claims, service-principal scope or observability contracts.

### Decision

Record the cross-project integration contract in
`docs/evidence/control-plane-integration.md` and model the future control plane
as planned external system `EXT-CONTROL-PLANE` with three planned flows into
the platform OIDC provider, telemetry collector and Unity Catalog REST API. The
platform will implement requirements additively in follow-up increments:

- Dex/OIDC must emit `groups`/security-group claims and support per-product
  service principals (multiple principals per product) while preserving current
  Portal/chaos RBAC;
- the collector must accept control-plane OTLP/HTTP logs/metrics/traces/audit
  with `d4.arch_id` and actor/principal attributes under existing redaction;
- Unity Catalog/Iceberg REST must accept product-scoped service-principal
  tokens/grants for the database deployment adapter and provide read-only
  trust/lineage observations for control-plane product cards.

The local reference implementation is additive: Dex static reference users
with `groups` claims, a public `control-plane` PKCE client and per-product
service-principal clients (`product-orders-*`, `product-catalog-*`,
`product-analytics-*`) with client-credentials group claims; UC product
principal identity/privilege provisioning via `compose/init/governance/provision-uc-authz.sh`; and
`REL-CONTROL-PLANE-IDP-01` / `REL-CONTROL-PLANE-UC-01` are active with
`plan_refs` to the integration page. Existing `svc-platform`, `svc-serving`,
`svc-agents` and Portal/chaos RBAC remain intact. Production workstation IdP
federation, OTLP collector control-plane dashboards/alerts, automated
read-only trust/lineage observation feeds and OpenBao hardening remain
follow-ups (`DP-T-006`, `DP-T-007`).

### Consequences

- **Positive:** requirements live with the platform architecture; both D4
  models remain self-contained/offline; planned flows show up in the system
  boundary without falsely claiming active integration.
- **Negative / Accepted costs:** platform Dex/collector/UC follow-up changes
  are still required for the control plane to integrate end to end; group
  claim names and product-principal provisioning must be coordinated across
  both repositories.
- **Follow-ups:** collector control-plane dashboards/tests and production
  OpenBao hardening (`DP-T-006`); automated read-only platform trust/lineage
  observation feed and finer per-schema product-principal scoping (`DP-T-007`);
  production workstation IdP federation replacing local static users. The
  control plane v0.4.0 exposes the contracted service-principal, catalog/trust
  card, signed Git sync/webhook, deployment/plan/rollback and Flowable
  workflow-task interfaces; the local reference create → plan → approve →
  apply → verify → rollback drill passed against this platform stack (see
  `docs/evidence/control-plane-integration.md` §8).

---

## DEC-DP-030 — Provider-neutral KeyVault capability with OpenBao behind a broker sidecar

- **Date:** 2026-12-19
- **Status:** accepted (local reference broker + OpenBao backend implemented; production hardening follow-ups recorded)
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-KEYVAULT`,
  `SYS-DATA-PLATFORM.CNT-KEYVAULT.CMP-BROKER`,
  `SYS-DATA-PLATFORM.CNT-KEYVAULT.CMP-OPENBAO`,
  `REL-KEYVAULT-KEYVAULT-01`, `REL-KEYVAULT-IDP-01`,
  `REL-CONTROL-PLANE-KEYVAULT-01`, `docs/evidence/keyvault-broker.md`

### Context

The control plane and platform services now need durable, centralized
credential/secret resolution for Git provider tokens, product service-principal
client credentials, Flowable credentials and future adapter secrets. Directly
embedding a specific secret manager SDK or giving applications direct access to
a keyvault service would lock the platform into one provider, widen the secret
exposure boundary, and make rotation/audit inconsistent. OpenBao (Apache-2.0,
Vault-compatible KV/API) is the preferred open-source backend, but the platform
must be able to swap to another keyvault/provider later.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Provider-neutral broker API/sidecar (FastAPI) with OpenBao first backend | Applications only know `secret://` + HTTP broker contract; swap providers behind adapter; central auth/prefix scoping/audit/redaction; no direct keyvault network exposure | one more sidecar/API to operate; broker availability is a dependency |
| 2 | Applications call OpenBao/Vault API directly | no broker hop | lock-in to OpenBao API/auth; each app needs provider client/token policy; wide secret access; harder audit/rotation |
| 3 | Per-app env files / compose `.env` only | simplest for local samples | not a keyvault capability; secret sprawl, no rotation/audit/provider swap |
| 4 | Cloud-managed secret manager first (AWS/Azure/GCP) | managed operations | account/cost/vendor lock; not portable for the open reference stack |

### Decision

Adopt option 1. Implement `CNT-KEYVAULT` with:

- a **provider-neutral broker API/sidecar** (`src/alembic_platform/governance/keyvault_broker`) exposing
  `POST /v1/secrets/resolve` (`{"reference": "secret://<path>"}` →
  `{"value": "..."}`) and a public `/health`; callers authenticate with
  Dex/OIDC bearer tokens, are checked against configurable client/group
  allowlists and secret path-prefix allowlists, and failures are fail-closed;
- a swappable `SecretProvider` interface with **OpenBao KV v2** as the first
  implementation (`OpenBaoProvider`, pinned image `openbao/openbao:2.7.4`);
  the provider is selected by configuration (`SECRET_MANAGER_PROVIDER`, default
  `openbao`) so a future provider adapter can be swapped without changing
  clients/broker routes;
- **no direct client access to OpenBao**: OpenBao has no published host port in
  the reference compose stack and is reachable only on the internal compose
  network by the broker using its own broker credential (`OPENBAO_TOKEN`,
  operator-supplied via env/secret store); all application/control-plane secret
  reads go through the broker API;
- audit/telemetry emit resolved references/paths and actor subject only, never
  secret values or broker/provider tokens; the broker returns values only in the
  authenticated response body and never caches/logs them;
- the control plane consumes secrets only through its provider-neutral
  `HttpSecretBrokerClient` (`secrets/broker.py`) using `secret://...` references;
  local-development environment fallbacks remain explicit and must not be used
  for production credentials.

The local reference runs OpenBao in dev mode for a lightweight loopback stack.
Production hardening (tracked as follow-ups) requires durable raft/file storage
on a bind mount with auto-unseal/AppRole, short-lived/periodic broker tokens,
lease/TTL-aware caching, rotation/break-glass procedures, and TLS between
broker, providers and clients.

### Consequences

- **Positive:** one stable secret contract for platform services and the
  external control plane; OpenBao is an implementation detail; least-privilege
  path-prefix scoping, OIDC authentication, auditability and provider
  portability are built in from the start.
- **Negative / Accepted costs:** broker becomes a critical runtime dependency
  for secret consumers (cached/rotated availability and HA are follow-ups);
  local dev-mode OpenBao is ephemeral and not production-safe; an extra
  sidecar/container and tests to operate.
- **Follow-ups:** production OpenBao storage/auto-unseal/AppRole/TLS,
  secret rotation and break-glass runbook, broker rate limiting/caching,
  seed/bootstrap automation through governed admin flow, and provider adapter
  conformance tests for an alternative backend.

---

## DEC-DP-031 — External project repositories, platform-owned Deployment API and a local Git/CI testbed

- **Date:** 2026-12-20
- **Status:** accepted (design; implementation handed off)
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-SOURCECONTROL`,
  `SYS-DATA-PLATFORM.CNT-CICD`, `SYS-DATA-PLATFORM.CNT-DEPLOYMENT`,
  `EXT-CONTROL-PLANE`, `EXT-GIT`, `docs/evidence/project-git-deployment.md`

### Context

Data-platform projects are products with their own lifecycles. They must not
be added to the core `data-platform` or `data-platform-control-plane`
repositories, and the platform must not become the operator of every project's
deployment pipeline. At the same time, the platform has to accept deployments
from Git-based pipelines, and projects without Git need a way to promote
changes between environments from the UI.

The control plane already has manifest sync, signed webhook intake and a
canvas pull-request export method, but no usable commit/PR path and no UI. The
data platform has deployment planning/adapters embedded in the control-plane
deployer rather than an environment-aware target API. The testbed has no local
Git forge or pipeline runner.

### Options Considered

| # | Option | Key Pros | Key Cons |
| :--- | :--- | :--- | :--- |
| 1 | Project repos external; platform exposes a Deployment API; control plane is a Git client + promotion UI; local testbed uses Forgejo + Woodpecker | Clear ownership; one deployment contract for Git and UI modes; reuses OSS tooling; real pipelines tested locally | Requires an environment-aware platform API and control-plane proposal/promotion work |
| 2 | Keep project deployment inside the control plane deployer | Already implemented planners/adapters | Makes the control plane an operator for every project; conflicts with project-owned deployment systems; duplicates environment routing |
| 3 | Put every project in the core repos | Simplest local build | Couples unrelated lifecycles; pollutes core system repos; breaks independent project deployment |
| 4 | Build a bespoke local Git server/runner | Exact fit | Reinvents mature OSS; high maintenance and security surface |

### Decision

Adopt option 1.

- **Project repositories are external.** Each project has its own repository
  and deployment system; project code and manifests never live in the core
  system repos.
- **The control plane is a Git client and governance UI.** It may bind to a
  project repository, create a branch/commit and open a pull request, and it
  tracks commit/pipeline status. It does not execute project deployment.
- **The platform owns a Deployment API (`CNT-DEPLOYMENT`).** Project pipelines
  and the control-plane UI promotion flow authenticate with scoped
  service-principal/OIDC tokens and request plan/apply/rollback for a named
  environment (`develop`, `uat`, `production`). The API routes to
  environment-scoped adapters (Unity Catalog/Iceberg, Kafka/Apicurio,
  Grafana), enforces idempotency and authorization, and records plan hash,
  source commit, pipeline run, actor and audit/telemetry events.
- **Projects run in one of two modes:** `git-managed` (deployment and
  promotion by the project's Git pipeline) or `ui-managed` (no Git; the
  control plane promotes immutable versions between environments through the
  Deployment API).
- **The local testbed uses existing OSS:** Forgejo for Git hosting and
  Woodpecker CI (server + Docker runner) for pipelines, loopback-only in a
  dedicated compose profile with PostgreSQL, Dex OIDC and OpenBao secret
  references. Pipelines call a portable platform deployment CLI rather than
  embedding deployment logic in pipeline YAML.

### Consequences

- **Positive:** project teams keep ownership of their repositories and
  pipelines; the platform has one auditable deployment target contract; the
  control plane stays a design/governance surface; the local testbed exercises
  real Git and CI instead of a bespoke product.
- **Negative / Accepted costs:** a new platform Deployment API and environment
  routing must be built and maintained; the control plane needs real Git write
  support and a promotion UI; running Forgejo/Woodpecker adds containers,
  storage, credentials and a root-equivalent local runner.
- **Follow-ups:** define the Deployment API OpenAPI contract and environment
  registry; add Forgejo/Woodpecker to the stack; extract/share the existing
  planner and adapters; complete control-plane commit/PR and promotion flows;
  verify both workflows end to end (`DP-T-011` to `DP-T-014`).

## DEC-DP-032 — Platform-hosted shared deployment engine and Git/UI deployment flows

- **Date:** 2026-12-20
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-DEPLOYMENT`, `SYS-DATA-PLATFORM.CNT-SOURCECONTROL`, `SYS-DATA-PLATFORM.CNT-CICD`, `EXT-CONTROL-PLANE`, `DP-T-011`–`DP-T-014`, `DEC-DP-031`

### Context

The Phase E boundary requires project repositories and CI pipelines to remain
external to the core repos while the platform provides one environment-aware
deployment target. The control plane previously hosted the planner/policy/
adapters inside its own deployer. A second deployment engine would duplicate
planning, policy and adapter semantics and drift from audit/provenance.

### Decision

- **The shared deployment engine lives in `data-platform`** under
  `src/alembic_platform/deployment/engine` (planner, policy, trust gate and adapters extracted
  from the control-plane deployer) and is executed by
  `SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API`.
- **Git-managed projects:** project pipelines send the project contract/config
  (desired state) plus `source` provenance (provider, repository, commit SHA,
  pipeline run) to `POST /api/v1/environments/{environment}/deployments`. The
  platform resolves environment targets/credentials through the secret broker,
  computes deterministic plans, enforces idempotency keys and plan-hash binding,
  applies/rolls back with the shared adapters and records audit events. The
  control plane never executes project deployment for these projects; it binds
  the repository, opens proposal branches/commits/PRs and displays pipeline/PR
  status.
- **UI-managed projects:** the control plane stores immutable project versions
  and, on explicit promotion/approval, stores/sends the desired-state version
  to the platform Deployment API (`versionRef` or `desiredState`) for
  `develop`/`uat`/`production`. The platform executes the plan/apply/rollback;
  the control plane records governance/approval state only.
- **Scoped authorization:** Deployment API tokens are verified via Dex OIDC
  and authorized by explicit project/environment/action scope grants
  (`config/deployment/deployment.yaml` plus `deployment_scopes` claim support). Cross-
  project and cross-environment requests fail closed. Environment credentials
  are `secret://platform/deployment/<env>/credentials` references resolved via
  the platform KeyVault broker.
- **Local testbed:** Forgejo (`codeberg.org/forgejo/forgejo:12.0.0`) and
  Woodpecker CI server/agent (`woodpeckerci/woodpecker-*:v3.21.0`) run
  loopback-only in the dedicated `gitci` compose profile with PostgreSQL,
  Dex clients and OpenBao-seeded deployment credentials. A separate demo
  project repository is the only place project manifests/code live.

### Consequences

- One deployment engine and one audit/provenance contract serve both Git and
  UI-managed projects. The control plane keeps legacy workspace UI/demo flows
  for compatibility but new project delivery uses the platform Deployment API.
- The Docker runner is root-equivalent locally and must stay loopback-only;
  rootless/isolated CI runners remain a hardening follow-up.

## DEC-DP-033 — Domain-aligned platform repositories, documentation IA and control-plane architecture publication

- **Date:** 2026-12-20
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-DOCS`, `SYS-DATA-PLATFORM.CNT-DOCS.CMP-SITE`, `EXT-CONTROL-PLANE`, `DP-T-015`

### Context

The platform code lived in a flat `apps/` tree while `src/` held only a placeholder
README. Documentation mixed user-facing guides, operations, spikes and generated
architecture views under separate technical folders, and the control-plane D4
architecture was only visible in the sibling repository. New platform domains
(storage, streaming, compute, catalog, semantics, serving, observability, agents,
delivery and documentation) need a consistent code and documentation structure.

### Decision

- Organize `data-platform` application code under `src/alembic_platform/<domain>/`,
  tests under `tests/<domain>/`, domain configs/contracts/IaC under domain folders,
  and scripts under `scripts/{d4,docs,delivery}`. Keep D4 governance files, generated
  `docs/architecture/` paths and tooling at the repository root for stability.
- Organize the documentation site by the same ten domains, keeping cross-domain
  start pages, shared connection guidance, reference, planning and evidence clearly
  separated. Update user/operator documentation for the Platform Deployment API,
  Forgejo/Woodpecker Git/CI testbed, Git-managed projects and UI-managed promotion.
- Publish the control-plane D4 architecture in the central site through a checked-in
  generated snapshot under `docs/domains/delivery/control-plane/` with provenance
  manifest and `--check` drift detection, including architecture views, overview,
  decisions, threat model, operations/runbooks and standards.
- Perform a clean cutover: update all templates, scripts, compose/Docker paths,
  tests and documentation; do not maintain a long-lived `apps.*` compatibility layer.

### Consequences

- Python packages, service entrypoints, Compose commands/volumes, D4 annotation
  roots/artifact globs and documentation links change together with full test and
  D4 evidence. The repository becomes navigable by domain while D4 generated paths
  remain deterministic and the documentation build stays self-contained.

## DEC-DP-034 — Alembic platform logo and technology-specific portal icons

- **Date:** 2026-12-20
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-PORTAL`, `SYS-DATA-PLATFORM.CNT-PORTAL.CMP-GALLERY`, `SYS-DATA-PLATFORM.CNT-DOCS.CMP-SITE`, `DP-T-016`

### Context

A new canonical brand asset, `alembic-logo.png`, was provided in the control
plane docs directory. The documentation site had no configured logo/favicon,
and the Platform Portal gallery could show the generic platform glyph for many
or all cards instead of technology-specific marks (missing per-container icon
mappings, a stale portal container after the repository move, and no explicit
check that gallery icons are distinct).

### Decision

- Adopt `alembic-logo.png` as the canonical Alembic platform logo for the
  documentation site header/favicon, the Platform Portal header/favicon and
  unknown-technology fallback, and the control-plane UI brand.
- Keep technology-specific icons for portal component tiles. Map every known
  container explicitly (including Trino, Portainer, KeyVault, Forgejo,
  Woodpecker CI and Platform Deployment) to a vendored local icon; use
  keyword rules only as a compatibility fallback and the platform logo only for
  genuinely unknown technologies.
- Verify with focused tests and portal docs verification that gallery tiles
  resolve distinct technology icons, every referenced asset is served, and the
  platform logo is present in the site/portal headers.

### Consequences

- Branding is consistent across the documentation site, portal and control
  plane, while component tiles remain recognisable by technology. No runtime
  CDN is introduced; all assets are vendored. The documentation/icon README and
  portal verification evidence are updated alongside the assets.


## DEC-DP-035 — Platform-owned PostgreSQL-to-Bronze Dagster ingestion job

- **Date:** 2026-12-20
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`, `SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER`, `DP-T-018`

### Context

Zava feedback `from-zava/013` found the control-plane pipeline asset trigger
correctly listed a configured Dagster job but no platform job existed for the
Zava PostgreSQL source, so `launchRun` returned `pipeline_job_not_found`. The
platform owns Dagster job code; project/control-plane UIs author pipeline
assets and parameters, not arbitrary executable job code.

### Decision

- Register `zava_bronze_ingestion` (and `zava_bronze_ingestion_schedule` at
  02:00 UTC) in the platform Dagster definitions. The job resolves the
  configured `secret://` reference through the KeyVault broker with an OIDC
  client-credentials token for `svc-platform`, reads non-vector base tables
  from the configured PostgreSQL schema, and writes each table to Iceberg
  under `<catalog>.<schema>.<table>` (defaults `platform.zava_bronze.<table>`)
  with `_source_table`, `_source_system`, `_ingested_at` and
  `_ingestion_run_id` metadata columns.
- Package the ingestion script in the `data-platform/ingest` image with
  `psycopg`; wire Dagster's compose service to the KeyVault broker, UC token
  exchange and lakehouse credentials. Job code remains platform-authored and
  versioned; control-plane pipeline assets reference registered job names and
  parameters.
- Grant `svc-platform` UC schema/table privileges on `platform.zava_bronze` in
  the authorization provisioning script so the platform ingestion identity can
  materialize project Bronze tables.

### Consequences

The control-plane pipeline asset trigger can launch real, audited ingestion
runs with run history and Bronze tables in Unity Catalog/Iceberg. Source
secrets remain transient environment values in the platform/Dagster boundary
and are redacted from logs/errors; the default job targets the local Zava
reference, and other sources require platform job code/config additions.
  - [x] documented


## DEC-DP-036 — Platform Silver/Gold transformation jobs and control-plane transformation trigger

- **Date:** 2026-12-20
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER`, `SYS-DATA-PLATFORM.CNT-INGEST.CMP-SEEDLOADER`, `DP-T-019`

### Context

Zava feedback `from-zava/015` found no Silver or Gold transformation jobs or
control-plane transformation authoring/trigger UI after Bronze ingestion was
delivered. Bronze tables are populated in `platform.zava_bronze.*`; Silver
`customers/products/product_categories/stores/orders/order_items/inventory/dates`
and Gold facts/dimensions/metrics were absent, leaving Tests 09/11/12/14
blocked.

### Decision

- Add platform-owned Dagster jobs `zava_silver_transformation` and
  `zava_gold_transformation` with 02:15/02:30 UTC schedules, packaged in the
  ingest image (`zava_transformations.py`). Silver cleanses/validates Bronze,
  preserves source identifiers and records per-table `dq_results`; Gold builds
  the dimensional model, business metrics and Gold DQ results in
  `platform.zava_gold.*`. Transformation code remains platform-owned/versioned;
  the control-plane UI authors pipeline assets and triggers registered jobs.
- Add control-plane transformation-run endpoints/table/UI
  (`POST/GET /api/v1/workspaces/{workspaceId}/transformations`) so the
  Workspace **Transformations** dialog can trigger Silver/Gold jobs with
  rationale, audit and durable run history.
- Grant `svc-platform` UC privileges on `zava_silver`/`zava_gold` and verify
  live transformation outputs/DQ results and Zava Test 09/11.

### Consequences

Silver and Gold tables are produced and observable in Unity Catalog; every
run leaves audited transformation history and DQ results. New layers or
sources require platform-owned transformation code/config; arbitrary user SQL
execution remains outside the reference control plane.


## DEC-DP-037 — Zava Gold reporting semantic model and Grafana Cube SQL datasource

- **Date:** 2026-12-20
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-CUBE.CMP-MODEL`, `SYS-DATA-PLATFORM.CNT-GRAFANA.CMP-DATASOURCES`, `DP-T-020`

### Context

Zava feedback `from-zava/017` (ZAVA-DEF-013) found report assets could not bind
Gold datasets or render real metrics/visuals because no Zava semantic model
existed for Metabase question reports and Grafana dashboards only rendered a
static metadata text panel. Gold facts/dimensions/metrics are materialized in
`platform.zava_gold.*` and queryable through Trino.

### Decision

- Register platform-owned Cube semantic models for the Zava Gold layer:
  `zava_sales` over `iceberg.zava_gold.fact_sales` joined to store/product/
  category/date dimensions, and `zava_inventory` over
  `iceberg.zava_gold.fact_inventory` joined to store/product/category
  dimensions. Expose the report-required measures (`net_sales`, `gross_sales`,
  `gross_profit`, `gross_margin`, `units_sold`, `order_count`,
  `average_order_value`, `inventory_quantity`, `inventory_value`) and
  dimensions (`store`, `store_name`, `is_online`, `store_type`, `product`,
  `product_name`, `category`, `category_name`, `type_name`, `month`, `year`,
  `order_date`, `snapshot_date`).
- Provision a Grafana PostgreSQL datasource (`cube-sql`, uid `cube-sql`)
  pointing at Cube's SQL API (`cube:15432`, database `cube`) through Grafana
  file provisioning and compose env wiring (`CUBE_SQL_USER`,
  `CUBE_SQL_PASSWORD`), so control-plane-managed dashboards can render data
  panels and filters against the same governed semantic model.
- Keep Cube models and datasource provisioning platform-owned/versioned; the
  control-plane report adapter only binds report definitions to the registered
  semantic model/dataset.

### Consequences

Grafana report dashboards and Metabase question reports can execute against
Zava Gold data through Cube/Trino. Cube credentials stay in environment
references and file provisioning; the control plane never receives Cube
credentials. Additional Gold models require platform-owned model changes.


## DEC-DP-038 — Seed Git provider credentials for the local control-plane broker path

- **Date:** 2026-12-21
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-KEYVAULT.CMP-BROKER`, `SYS-DATA-PLATFORM.CNT-DEPLOYMENT`, `DP-T-021`

### Context

Zava feedback `from-zava/021` (ZAVA-DEF-014) found the local Git-integrated
control-plane proposal flow returned HTTP 503 `secret_unavailable` until the
Forgejo provider token was manually written to OpenBao at
`secret/data/control-plane/git/forgejo/token`. Local setup seeded other
references but omitted this Git provider reference; control-plane
`control-plane-up.sh` also did not seed it from its configured
`GIT_FORGEJO_TOKEN`.

### Decision

- Add a platform bootstrap script `scripts/delivery/seed_git_provider_secrets.py`
  and compose one-shot `git-provider-secret-init` (apps/gitci profiles) that
  write configured `GIT_FORGEJO_TOKEN` (and optional `GIT_GITEA_TOKEN`) values to
  OpenBao paths `control-plane/git/forgejo/token` and
  `control-plane/git/gitea/token` as KV v2 `value` fields. Empty configuration
  skips cleanly with a clear message; failures retry and fail closed without
  printing values.
- Update `compose/.env.example` and local Git/CI/deployment guides to document
  `GIT_FORGEJO_TOKEN` and the exact broker path, and ensure deployment-api waits
  for provider secret seeding when configured.
- Control-plane `scripts/control-plane-up.sh` also seeds
  `control-plane/git/forgejo/token` from its local `GIT_FORGEJO_TOKEN` into the
  running OpenBao container so existing control-plane `.env` setups work
  without manual `kubectl`/`bao` style commands; explicit provider references
  remain resolved only through the authenticated KeyVault broker.

### Consequences

Fresh local Git/CI stacks seed the provider token reference automatically when
the placeholder/local token is configured, unblocking UI proposals without
manual OpenBao writes. Missing configuration still fails closed at proposal
time; production uses secret-manager provisioning and rotation.


## DEC-DP-039 — Local credentials documentation page and Portal Git/CI overview UI

- **Date:** 2026-12-21
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-DOCS.CMP-SITE`, `SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW`, `DP-T-022`

### Context

Operators and acceptance agents repeatedly had to inspect multiple `.env` files,
evidence pages and native URLs to discover local logins for each system, and
there was no single local UI listing Forgejo repositories and Woodpecker CI
pipelines. The native Forgejo and Woodpecker UIs existed but were not linked or
summarized from the Platform Portal.

### Decision

- Add a documentation-site page `reference/local-credentials.md` listing
  usernames and passwords/local reference logins for every system in the
  loopback reference stack, plus service/API credential names and explicit
  guidance that git-ignored `.env` files are the source of truth. Only committed
  local placeholders and documented local reference credentials appear in
  docs; no runtime secrets, tokens or generated keys are copied into Git.
- Add a read-only Platform Portal **Git & CI** overview UI (`/git` and
  `/api/git`, served by the existing landing/overview component) showing Forgejo repositories and Woodpecker repositories/recent
  pipelines, with links to the native Forgejo and Woodpecker UIs. Portal reads
  provider URLs/tokens from environment/read-only mounted cache config, never
  returns tokens, fails gracefully with direct UI links when the `gitci`
  profile or tokens are unavailable, and never exposes secret values.
- Add Forgejo and Woodpecker links to the Portal navigation cards and document
  the new page/UI in the Portal evidence and delivery guides.

### Consequences

Operators get one loopback page with the local reference logins (subject to
git-ignored local overrides) and one portal view over repositories and CI
pipelines. The Portal remains read-only for Git/CI and secrets stay out of
documentation commits and API responses.


## DEC-DP-040 — External loopback URL for Forgejo/Woodpecker OAuth sign-in

- **Date:** 2026-12-21
- **Status:** accepted
- **Deciders:** data-platform-team
- **Traceability:** `SYS-DATA-PLATFORM.CNT-SOURCECONTROL.CMP-FORGE`, `SYS-DATA-PLATFORM.CNT-CICD.CMP-SERVER`, `DP-T-023`

### Context

Woodpecker OAuth sign-in redirected browsers to the internal compose address
`http://forgejo:3000` (and the service port was not the published loopback
port), so clicking Sign in outside the compose network failed. Setting the
Forgejo public URL alone broke pipeline clones because repository clone URLs
then pointed at the host loopback alias, which is unreachable from the
Woodpecker runner network, while setting the internal URL alone broke browser
sign-in and OAuth token exchange.

### Decision

- Treat `FORGEJO_PUBLIC_URL` (default `http://forgejo.localhost:13030`) as the
  single external loopback URL for Forgejo: Forgejo `ROOT_URL`, Woodpecker
  `WOODPECKER_EXPERT_FORGE_OAUTH_HOST`, Portal links and documentation use it.
  `forgejo.localhost` maps to loopback in browsers and to the `forgejo` compose
  service inside the Woodpecker server through a Docker network alias, so both
  the browser redirect and server-side OAuth token exchange work without
  exposing the internal service name or binding a non-loopback port.
- Keep Forgejo and Woodpecker serving on port 13030 internally and published
  only on `127.0.0.1:13030`; expose Woodpecker on `127.0.0.1:13032`.
- Register both the external `http://127.0.0.1:13032/authorize` and internal
  `http://woodpecker-server:8000/authorize` OAuth redirect URIs during local
  setup, and keep the webhook target internal (`WOODPECKER_EXPERT_WEBHOOK_HOST`).
- Inject `GIT_CONFIG_*` URL rewrites through `WOODPECKER_ENVIRONMENT` so
  pipeline clone steps rewrite the external Forgejo origin to
  `http://forgejo:13030/` without changing the visible browser URL. This keeps
  fresh repository activations cloning successfully from the runner network.

### Consequences

Clicking Sign in on Woodpecker redirects to the external loopback address and
completes OAuth without an internal-host error; the Portal and docs expose the
same canonical Forgejo URL. Pipeline clones continue to use the internal compose
service address, including for newly activated repositories. `FORGEJO_PUBLIC_URL`
can override the origin consistently in compose and env example.
