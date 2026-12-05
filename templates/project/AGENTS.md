# Project Agent Instructions

This project uses **D4 — Decomposable Diagram-Driven Documentation**.

## Read first

- [D4 skill](https://github.com/PaulKirwan/d4-docs/blob/main/skills/d4/SKILL.md)
- [Architecture notes](docs/architecture/README.md)
- [`system.arch.yaml`](system.arch.yaml)

## Rules

- The `.arch.yaml` sidecar is the source of truth. Never hand-edit generated
  `.mmd`, `.drawio`, or `.puml` artifacts.
- v1.0 supports Mermaid, Draw.io, PlantUML, Structurizr, Markdown pages, and architecture indexes.
- Keep IDs, statuses, types, and annotations consistent with the D4
  specification.
- Run the compiler after sidecar changes and the linter before declaring work
  done.
- Do not commit secrets or customer data in the sidecar or docs.

## Commands

```bash
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 2 --out docs/architecture/L2.mmd
python3 tools/d4_compile.py tickets --arch system.arch.yaml --out docs/planning/tickets.md
python3 d4_linter.py --arch system.arch.yaml --src src --tests tests --iac iac
```
