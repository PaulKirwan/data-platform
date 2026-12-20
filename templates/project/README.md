# {{Project Name}}

This project uses **D4 — Decomposable Diagram-Driven Documentation**.

- Source of truth: `system.arch.yaml`
- Architecture docs: `docs/architecture/`
- Agent instructions: `AGENTS.md` and `skills/d4/SKILL.md`

## First steps

1. Replace the `{{placeholders}}` in `system.arch.yaml`.
2. Compile the diagrams: `python3 scripts/d4/compile-all.py --arch system.arch.yaml`.
3. Add `@arch-id` / `@arch-rel` annotations to code and tests.
4. Run `python3 d4_linter.py --arch system.arch.yaml --src src --tests tests --iac iac`.
