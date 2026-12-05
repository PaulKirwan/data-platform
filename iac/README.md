# Infrastructure as Code

Annotate active containers so the linter can verify traceability — see
`skills/d4/SKILL.md` for the exact syntax. Terraform resources carry an
`ArchID` tag (or `arch_id` attribute) whose value is the container ID.

`planned` and `deprecated` containers are exempt.
