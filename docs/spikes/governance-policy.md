# D4 v2.0.0 adoption — risk tier, policy and operational conformance

- date: 2026-12-18
- d4-docs-ref: PaulKirwan/d4-docs @ v2.0.0 (includes v1.7.1)
- policy: `d4.policy.yaml`
- result: `SYS-DATA-PLATFORM` tier **high**, conformance **conformant**
  (0 errors, 36 warnings within the 40-warning budget)

## Vendored tooling

The vendored D4 tooling, schemas and linter were updated to **v2.0.0** and the
temporary v1.7 linter path-normalization patch was removed (the v1.7.1 fix is
included in v2.0.0). New files are `tools/d4_policy.py`,
`tools/d4_conformance.py`, `schema/d4-policy.schema.json` and
`d4.policy.yaml`; `tools/d4_portfolio.py` and `tools/d4.py` gained the policy
and conformance commands.

## Policy and CI

`d4.policy.yaml` follows the v2.0 policy schema (`policy_version: "1.0"`),
declares all four closed tiers and assigns `SYS-DATA-PLATFORM` to `high` with
owner `data-platform-team`. The high tier requires assurance sections `scan`,
`contracts`, `ewp`, `evidence`, `execution` and `drift`, allows at most 0
errors and 40 warnings, and requires a drift snapshot no older than 24 hours.

CI now runs:

1. `d4.py policy validate --policy d4.policy.yaml` in preflight;
2. `d4.py conformance --policy d4.policy.yaml --assurance build/d4/assure.json
   --json --out build/d4/conformance.json` immediately after `d4 assure`, as
   a **blocking** gate (exit 1 fails CI; exit 2 is an input error);
3. `d4.py portfolio --policy d4.policy.yaml` alongside runtime and assurance;
   portfolio still tolerates exit 0/1 because base assurance warnings produce
   `attention: warning` even when conformance is conformant;
4. upload of `build/d4/` including `conformance.json` and the policy-annotated
   `portfolio.json`.

## Results (2026-12-18)

| Command | Result |
| :--- | :--- |
| `d4.py policy validate --policy d4.policy.yaml` | exit 0; 1 system assignment, 4 tiers |
| `d4.py policy list --policy d4.policy.yaml` | `SYS-DATA-PLATFORM` -> `high` (`explicit`, owner `data-platform-team`) |
| `d4.py assure ...` | pass; 6 sections; **0 errors, 36 warnings** |
| `d4.py conformance --policy d4.policy.yaml` | exit 0; **conformant**; no findings |
| `d4.py portfolio --policy d4.policy.yaml` | exit 1 (attention warning from base warnings); `conformant: 1`, `non_conformant: 0`, risk `high` explicit |
| Runtime snapshot (`--inventory compose`) | 104 components, 166 dependencies, 4 contracts; drift clean |
| `d4_linter.py --strict-tickets` | 0 errors, 53 warnings |
| `d4.py scan` | 0 errors/33 warnings; **0 missing / 0 ghost** (104 active nodes, 189 relationships) |

## Feedback to D4 v2.0

1. **Tier and system model.** The four closed tiers and system-level
   classification fit this repository: it is one system with one assurance
   report, and `high` captures its governed-data and control-plane risk. We
   did not need a custom tier. The policy file is a natural reviewed artifact
   next to `system.arch.yaml`.
2. **Warning budget.** A per-system/tier `max_warnings` is practical as an
   initial gate: 36 current warnings sit under a deliberate 40-warning budget.
   However, the warnings mix IaC-linkage findings (`D4-G054`) with
   reference-only contract-kind findings (`D4-G077`), so a single total can
   mask a new contract warning under known linkage debt. Section-specific or
   severity-class budgets (or a warning-code budget) would be a useful
   refinement; we would tighten `max_warnings` as linkage findings close.
3. **Clock and freshness.** `--now` and the 24-hour high-tier threshold fit
   our collector cadence: CI collects a fresh runtime snapshot immediately
   before `assure`/`conformance`, and local deterministic investigations can
   pin `--now`. The later interactive check must refresh the snapshot rather
   than relying on a day-old report, which is the intended behavior.
4. **Component-level risk and extra requirements.** System-level tiers are
   sufficient for this single platform today; component-level risk would
   become useful if a system mixes high-risk control/agent writers with
   low-risk documentation components. More `required_sections` are not needed
   beyond the existing six for the high tier. No exception-approval workflow
   or hosted dashboard is required in this phase.
