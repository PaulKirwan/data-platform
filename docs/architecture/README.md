# Architecture Documentation

The source of truth is [`../../system.arch.yaml`](../../system.arch.yaml).
Diagrams in this directory are compiled views; never edit them by hand.

## Generated views

| Zoom | Focus | Artifact |
| :--- | :--- | :--- |
| L1 | system + externals/persons | [`L1.mmd`](L1.mmd) |
| L2 | all containers | [`L2.mmd`](L2.mmd) |
| L3 | Spark Compute | [`L3-spark.mmd`](L3-spark.mmd) |
| L3 | Data Pipelines | [`L3-pipelines.mmd`](L3-pipelines.mmd) |
| L3 | Unity Catalog | [`L3-uc.mmd`](L3-uc.mmd) |
| L3 | Semantic Layer | [`L3-semantic.mmd`](L3-semantic.mmd) |
| L3 | Telemetry Collection | [`L3-telemetry.mmd`](L3-telemetry.mmd) |
| L3 | Agent Runtime | [`L3-agents.mmd`](L3-agents.mmd) |

The planning work breakdown (Epic/Story/Integration tasks) is compiled to
[`../planning/tickets.md`](../planning/tickets.md).

## Generate views

```bash
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 1 --out docs/architecture/L1.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 2 --out docs/architecture/L2.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 3 --focus SYS-DATA-PLATFORM.CNT-SPARK --out docs/architecture/L3-spark.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 3 --focus SYS-DATA-PLATFORM.CNT-PIPELINES --out docs/architecture/L3-pipelines.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 3 --focus SYS-DATA-PLATFORM.CNT-UC --out docs/architecture/L3-uc.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 3 --focus SYS-DATA-PLATFORM.CNT-SEMANTIC --out docs/architecture/L3-semantic.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 3 --focus SYS-DATA-PLATFORM.CNT-TELEMETRY --out docs/architecture/L3-telemetry.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 3 --focus SYS-DATA-PLATFORM.CNT-AGENTS --out docs/architecture/L3-agents.mmd
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
```

Add Draw.io or PlantUML targets in the sidecar as needed.

## Review

Use the D4
[diagram review checklist](https://github.com/PaulKirwan/d4-docs/blob/main/templates/documents/diagram-review-checklist-template.md)
before merging diagram changes. Cross-boundary `EXT-*` flows require security
review — the linter reports each declared cross-boundary flow as a `D4-L031`
advisory on every run.
