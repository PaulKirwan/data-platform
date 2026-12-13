---
name: D4 Documentation
description: Use when designing, documenting, or scaffolding a software system with D4; create or update .arch.yaml sidecars, compile diagrams and tickets, add traceability annotations, and run the linter.
---

# D4 Documentation Skill

Use D4 whenever the user asks to design a system, document its architecture,
create architecture diagrams, generate an implementation work breakdown, or keep
diagrams/code/tickets in sync.

D4 is documentation-as-code: the `.arch.yaml` sidecar is the source of truth;
diagrams and tickets are deterministic compiled views. Never hand-edit generated
artifacts.

## Read first

- [Quick reference](references/quick-reference.md)
- [Minimal example](references/minimal-example.md)
- [D4 specification](https://github.com/PaulKirwan/d4-docs/blob/main/docs/specification.md)
- [Compiler contract](https://github.com/PaulKirwan/d4-docs/blob/main/docs/compiler.md)
- [Linter contract](https://github.com/PaulKirwan/d4-docs/blob/main/docs/linter.md)
- [Workflow templates](https://github.com/PaulKirwan/d4-docs/tree/main/templates/documents)

If the project already has D4 docs, read its `system.arch.yaml` and
`docs/architecture/` before proposing changes.

## Workflow

### 1. Inventory the system

Identify:

- the system boundary and name (`SYS-*`);
- containers/deployable units (`SYS-*.CNT-*`);
- components inside containers (`SYS-*.CNT-*.CMP-*`);
- external systems (`EXT-*`);
- people/actors (`PER-*`);
- directed relationships (`REL-<SRC>-<TGT>-<NN>`).

For a new project, start from `system.arch.yaml` scaffolded by
`tools/d4_init.py` or copy `templates/documents/sidecar-starter-template.yaml`.

### 2. Write or update the sidecar

Required rules:

- Use the ID taxonomy and dot-notation from the spec.
- Component relationship abbreviations use the **containing container** name.
- Containers/components/relationships carry `planned`, `active`, or
  `deprecated`; `active` is the default.
- `planned` and `deprecated` are exempt from code annotations.
- Declare a `type` on every container/component/external/person.
- Declare render targets; `focus` is required only for level 3.
- v1.0 supports `mermaid`, `drawio`, `plantuml`, `structurizr`, `markdown`, and `architecture-index`.

Validate the model before compiling.

### 3. Compile diagrams

From the project root:

```bash
python3 tools/d4_compile.py render \
  --arch system.arch.yaml \
  --target mermaid --level 2 \
  --out docs/architecture/architecture-L2.mmd
```

Repeat for the required targets/levels. Each artifact must carry the provenance
header with `model-sha256`; never edit it by hand.

Draw.io output uses a deterministic layered layout with orthogonal waypoints
and wrapped edge labels. If a view is too dense, define a named view in
`d4.views.yaml` and compile it instead of duplicating the sidecar:

```yaml
view_version: "1.0"
views:
  - id: VIEW-L2-DATAFLOW
    sidecar: system.arch.yaml
    level: 2
    format: drawio
    output: docs/architecture/L2-dataflow.drawio
    include:
      protocols: [Kafka, JDBC]
```

```bash
python3 scripts/compile-all.py --arch system.arch.yaml --views d4.views.yaml
```

A 14-node L3 view should have no overlapping labels. A 25-container/100+-edge
L2 view should be split or accepted only if it remains legible. The linter
reports `D4-L057` density, `D4-L058` label overlap, and `D4-L059` edge routing.

### 4. Generate the work breakdown

```bash
python3 tools/d4_compile.py tickets \
  --arch system.arch.yaml \
  --out docs/planning/tickets.md
```

Use the generated Epic/Story/Integration Task list to create real tickets. Each
ticket carries a stable local `D4-T-<8 hex>` ID; write tracker IDs (or the local
IDs until filed) back into `plan_refs` in the sidecar.

### 5. Define governed intent

Use a separate `*.ewp.yaml` for bounded work. Do not add EWP fields to the
sidecar. A package references stable architecture and contract IDs, states its
acceptance criteria and evidence requirements, and declares permissions without
enforcing them:

```yaml
ewp_version: "1.0"
packages:
  - id: EWP-PAY-API-01
    title: Harden payment authorization idempotency
    status: approved
    owner: payments-team
    created: 2026-12-13
    updated: 2026-12-13
    intent: Make authorization idempotent without changing the public API.
    architecture:
      containers: [SYS-PAY.CNT-API]
      relationships: [REL-API-LEDGER-01]
    contracts: [CONTRACT-PAYMENTS-OPENAPI]
    acceptance_criteria:
      - id: AC-01
        text: Duplicate requests are idempotent.
        verification: test
    evidence_requirements:
      - id: EVR-01
        type: test
        description: Duplicate-request tests.
```

Declare contract references in `d4.contracts.yaml` and evidence records in
`*.evidence.yaml`. Validate all three:

```bash
python3 tools/d4.py contracts validate --contracts d4.contracts.yaml --arch system.arch.yaml
python3 tools/d4.py ewp validate --ewp docs/planning/payment.ewp.yaml --arch system.arch.yaml --contracts d4.contracts.yaml
python3 tools/d4.py evidence validate --evidence docs/planning/payment.evidence.yaml --arch system.arch.yaml --ewp docs/planning/payment.ewp.yaml --contracts d4.contracts.yaml
```

`d4 evidence record` fills the timestamp, sidecar hash, artifact paths relative
to the evidence file, and artifact hashes. Use `--append` to write the record:

```bash
python3 tools/d4.py evidence record --evidence docs/planning/payment.evidence.yaml \
  --id EVD-PAY-API-01 --type test --status pass --result "12 passed" \
  --tool pytest --tool-version 8.3.0 --arch system.arch.yaml \
  --subject-arch SYS-PAY.CNT-API --artifact artifacts/pytest-summary.txt --append
```

Use `python3 tools/d4.py diff --before <base> --after <sidecar>` to review
semantic architecture changes. v1.4 validates these artifacts; it does not scan
source or enforce permissions.

### 6. Add traceability annotations

Code:

```text
@arch-id: SYS-NAME.CNT-NAME.CMP-NAME
@arch-rel: REL-API-STRIPE-01
```

IaC:

```hcl
tags = { ArchID = "SYS-NAME.CNT-NAME" }
```

Tests:

```text
Test_REL_<SRC>_<TGT>_<NN>_<Behaviour>
```

Only `active` entities require annotations.

### 7. Run the linter

```bash
python3 d4_linter.py \
  --arch system.arch.yaml \
  --src src \
  --tests tests \
  --iac iac
```

Fix diagnostics before declaring the work done:

- `D4-L011`/`L012` — missing code/test annotation.
- `D4-L013`/`L014` — ghost annotation not in the sidecar.
- `D4-L021` — stale artifact; recompile.
- `D4-L001` — duplicate ID across sidecars.
- `D4-E005`/`L006` — level/focus mismatch.
- `D4-L030` — cross-boundary change needs security review.

### 8. Record the documentation

For non-trivial work, update:

- the spec/plan/tasks/evidence using `templates/documents/`;
- the architecture README with the generated diagram links;
- the decision log for architectural choices.

## Guardrails

- Do not invent fields, statuses, ID formats, or render targets.
- - Do not commit binary exports; commit `.mmd`, uncompressed `.drawio`, and `.puml`.
- Do not put secrets or customer data in a sidecar.
- Treat cross-boundary `EXT-*` flows as security review items.
- If docs and tooling disagree, stop and fix the contract first.
