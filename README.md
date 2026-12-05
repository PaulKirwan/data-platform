# Open Standards Data Platform

A model implementation of a modern data platform built entirely on open
source projects and open standards — explored, documented with
[D4](https://github.com/PaulKirwan/d4-docs) (diagram-driven documentation as
code), and run locally on a laptop with Docker Compose.

**Architecture source of truth:** [`system.arch.yaml`](system.arch.yaml) —
edit the sidecar, recompile the views, run the linter. Never edit generated
artifacts.

## The platform in one paragraph

Apache Kafka streams trip events from a seeded NYC TLC open-data domain into
Apache Iceberg tables on S3-compatible storage, governed by OSS Unity Catalog
(PostgreSQL metastore) exposing the Iceberg REST Catalog API. Apache Spark is
reached three ways — Livy (REST jobs), Spark Connect (gRPC sessions) and a
Thrift Server (JDBC) — and runs the lambda (batch + speed) and kappa pipeline
patterns under study. The platform is self-observing: OpenTelemetry telemetry
rides its own event streaming into Iceberg observability tables, replayable
by its own compute and surfaced in Grafana. A semantic layer
(Apache Ossie) and an ontology layer connect an agentic layer to the data;
agents interrogate the platform and act as a prototype monitoring system.
A chaos harness crashes components and disks to demonstrate recovery.

## Key docs

| Doc | What it is |
| :--- | :--- |
| [`system.arch.yaml`](system.arch.yaml) | Architecture source of truth (D4 sidecar) |
| [`docs/architecture/index.md`](docs/architecture/index.md) | Generated architecture landing page |
| [`docs/architecture/`](docs/architecture/README.md) | Compiled views: Mermaid, Draw.io, PlantUML, Structurizr, Markdown pages |
| [`docs/planning/tickets.md`](docs/planning/tickets.md) | Compiled work breakdown |
| [`docs/decisions.md`](docs/decisions.md) | Architecture decision log (DEC-DP-001…015) |
| [`docs/telemetry-schema.md`](docs/telemetry-schema.md) | Telemetry topic/envelope contract (pre-build) |
| [`docs/versions.md`](docs/versions.md) | Version matrix and pre-build integration spike checklist |

## Working with the D4 tooling

```bash
# after changing system.arch.yaml: compile every declared target
python3 scripts/compile-all.py --arch system.arch.yaml
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
# validate before declaring work done
python3 d4_linter.py --arch system.arch.yaml --src src --src apps --tests tests --iac iac --iac compose
```

## Running the platform foundation

```bash
cd compose && cp .env.example .env && bash verify-foundation.sh
```

See [`compose/README.md`](compose/README.md). The DEC-DP-013 pre-build gate is
satisfied: spike stages 1–3 plus the foundation verification all pass —
[`docs/spikes/`](docs/spikes/).

Agent instructions live in [`AGENTS.md`](AGENTS.md); feedback between this
project and the d4-docs maintainer travels via `~/repos/agent-comms/`.
