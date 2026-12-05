# Architecture Documentation

The source of truth is [`../../system.arch.yaml`](../../system.arch.yaml).
Diagrams and the generated `index.md` landing page are compiled views; never
edit them by hand.

Compile the landing page after the sidecar is valid:

```bash
python3 tools/d4_compile.py render --arch system.arch.yaml --target architecture-index --level 1 --out docs/architecture/index.md
```

## Generate views

```bash
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 1 --out docs/architecture/L1.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 2 --out docs/architecture/L2.mmd
python3 tools/d4_compile.py render --arch system.arch.yaml --target mermaid --level 3 --focus SYS-NAME.CNT-NAME --out docs/architecture/L3-NAME.mmd

# Human-readable page for reviewers
python3 tools/d4_compile.py render --arch system.arch.yaml --target markdown --level 2 --out docs/architecture/L2.md
```

Add Draw.io, PlantUML, Structurizr, or more Markdown targets in the sidecar as
needed. The generated `.md` page renders its embedded Mermaid view on GitHub,
GitLab, and mkdocs/mkdocs-material.

## Review

Use the D4
[diagram review checklist](https://github.com/PaulKirwan/d4-docs/blob/main/templates/documents/diagram-review-checklist-template.md)
before merging diagram changes. Cross-boundary `EXT-*` flows require security
review.
