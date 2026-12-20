# Architecture Documentation

The source of truth is [`../../system.arch.yaml`](../../system.arch.yaml).
Diagrams and the generated `index.md` landing page are compiled views; never
edit them by hand.

Compile every declared target with one deterministic command:

```bash
python3 scripts/d4/compile-all.py --arch system.arch.yaml
```

This also generates the landing page `index.md` and every Mermaid, Draw.io,
PlantUML, Structurizr, and Markdown target declared in the sidecar.

For a single view:

```bash
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 2 --out docs/architecture/L2.mmd
```

Add Draw.io, PlantUML, Structurizr, or more Markdown targets in the sidecar as
needed. The generated `.md` pages render their embedded Mermaid views on GitHub,
GitLab, and mkdocs/mkdocs-material.

## Review

Use the D4
[diagram review checklist](https://github.com/PaulKirwan/d4-docs/blob/main/templates/documents/diagram-review-checklist-template.md)
before merging diagram changes. Cross-boundary `EXT-*` flows require security
review.
