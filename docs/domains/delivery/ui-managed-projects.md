# UI-managed projects

A **UI-managed** project has no repository pipeline. The control plane holds
immutable desired-state versions and provides an explicit promotion workflow
through the platform Deployment API; it never executes deployment itself.

## Workflow

1. **Create immutable version:** the project builder saves a desired-state
   snapshot in the control plane. Versions are content-addressed with a hash and
   are immutable once created.
2. **Review promotion diff:** select the source environment/version and target
   environment (`develop`, `uat` or `production`); the control plane computes a
   structural diff against the current target state.
3. **Approval with separation of duties:** request promotion with a rationale;
   an approver different from the requester approves or rejects. The control
   plane enforces `requester != approver` and requests fail closed where configured.
4. **Platform execution:** on approval, the control plane stores the immutable
   version on the platform Deployment API and submits plan/apply using its
   scoped `svc-control-plane` service principal. The platform plan hash is bound
   to the promotion record; apply uses the shared deployment engine.
5. **Rollback:** an authorized rollback request submits a rollback promotion to
   the platform Deployment API and records the governance/audit trail in the
   control plane.
6. **Failure handling:** platform outage or stale plan marks the promotion
   failed and returns a service-unavailable error; no alternate deployment
   engine runs in the control plane.

## Delivery-mode rules

- Projects are configured as `git-managed` or `ui-managed`. `git-managed`
  projects reject UI promotion; `ui-managed` projects use the flow above.
- The control plane records governance, approval, audit and version metadata;
  the platform owns environment routing, credentials, adapters and execution.
- Credentials remain environment/secret references only; browser, audit,
  telemetry and logs never contain tokens or secret values.

## Control-plane surface

The separate `data-platform-control-plane` repository serves API on
`127.0.0.1:8100` and UI on `127.0.0.1:8101` (see its compose profile and
runbooks). Its published D4 architecture, decisions and threat model live under
[Control plane architecture](control-plane/index.md).

## Verification

The dual-workflow drill in the sibling repository
(`scripts/control-plane-git-e2e.py`) verifies workflow 1 (UI proposal → PR →
Woodpecker pipeline → Deployment API), workflow 2 (IDE PR → pipeline), and
workflow 3 (UI-managed promotion `develop → uat → production` with approval,
production rollback and cleanup).
