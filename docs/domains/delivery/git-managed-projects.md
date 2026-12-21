# Git-managed projects

A **Git-managed** project owns its repository, contract/config and deployment
pipeline. The control plane can bind to the repository, create reviewable
branches/commits/pull requests and display PR/pipeline/drift status, but it does
not execute project deployment. The project pipeline submits the desired state
to the Platform Deployment API.

## Repository model

A project repository contains its own application code, contract/config (for
example `project.yaml`) and CI pipeline definition. It is never added to the
core `data-platform` or `data-platform-control-plane` repositories.

```text
external project repo
├── project.yaml                 # desired-state contract/config (environment names only)
├── .woodpecker.yaml             # or GitHub Actions/GitLab CI pipeline
└── application code ...
```

No secrets or credentials belong in the repository. Reference pipeline secrets
by CI secret names; local testbed secrets are configured by the setup script
without printing values.

## Pipeline flow

1. A developer edits in an IDE or proposes a change from the control plane UI.
2. The control plane creates a branch, commit and pull request in the project
   repository using the configured Git provider integration; base-commit
   mismatch conflicts fail closed (no force-push).
3. Review and merge in the project repository.
4. The project pipeline runs on merge/tag and calls:
   `python3 -m alembic_platform.deployment.cli`.
5. The CLI obtains a short-lived scoped OIDC token and submits
   `plan`/`apply`/`rollback` to the platform Deployment API.
6. The platform routes to the logical environment target, executes the shared
   engine, and records plan hash, source provenance, audit and telemetry.

## Environment promotion

Project workflows decide promotion between `develop`, `uat` and `production`
(for example branch/tag triggers). The platform records the submitted
environment and refuses cross-environment scopes. Manifests contain environment
names and secret references only; inline credential fields are rejected.

## Control-plane UI support

The **Git & Promote** view supports repository binding, “Save and propose
change”, PR link/commit SHA, pipeline status and manifest drift
(`in-sync`, `drifted`, `unknown`). For `git-managed` projects, UI promotion is
rejected by policy because deployment belongs to the project pipeline.

## Local testbed

Use [Forgejo + Woodpecker](git-ci.md) and the reusable
[`templates/project/woodpecker.yaml`](https://github.com/PaulKirwan/data-platform/blob/main/templates/project/woodpecker.yaml).
See the [Platform Deployment API](deployment-api.md) for scope and retry
semantics.

## Provider credential references

Repository bindings accept an optional `credentialsRef` (UI label **Credentials
reference**; default `secret://control-plane/git/forgejo/token`). The control
plane resolves that reference through the authenticated KeyVault broker and
never stores or returns the token itself. For local Git/CI stacks,
`git-provider-secret-init` seeds `control-plane/git/forgejo/token` from
`GIT_FORGEJO_TOKEN` (see [Git/CI testbed](git-ci.md)).
