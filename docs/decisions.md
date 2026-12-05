# Decision Log: Open Standards Data Platform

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

---

## DEC-DP-007 — High availability demonstrated by a chaos harness

- **Date:** 2026-12-05
- **Status:** accepted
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
