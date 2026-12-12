# Vendored skill: drawio-skill

Third-party Agent Skill, vendored unmodified except for the auto-invoke flag
below.

| Field | Value |
| --- | --- |
| Upstream | https://github.com/Agents365-ai/drawio-skill |
| Version | 3.5.0 |
| Commit | `6901378` (`fix(tfimports): keep same-named resources in different folders apart`) |
| Vendored on | 2026-12-12 |
| License | MIT (see `LICENSE`) |

## Local change

`SKILL.md` frontmatter gains `"opencode/autoinvoke": true` inside the existing
`metadata` mapping. Upstream sets `disable-model-invocation: true`, which
OpenCode maps to "hide from the model's available list"; the explicit
`opencode/autoinvoke` key wins and lets OpenCode advertise the skill for
diagram requests. Other hosts keep upstream's manual-invocation behavior.

Re-apply after an update if the line does not survive:

```diff
-"platforms":["macos","linux","windows"]}
+"platforms":["macos","linux","windows"],"opencode/autoinvoke":true}
```

## Security review

Reviewed 2026-12-12 at the commit above. No malicious, obfuscated, or
exfiltrating code found.

- Subprocesses use argv arrays only; no `shell=True`, `os.system`, `eval`, or
  `exec`.
- No credential, SSH, cloud-config, or `.env` access.
- Network is opt-in and allowlisted: `aiicons.py --embed` and
  `dbxicons.py --embed` fetch pinned icon SVGs over HTTPS from unpkg,
  simple-icons, and raw.githubusercontent. No telemetry, no POSTs.
- Inputs parsed with `yaml.safe_load` and `ElementTree`; HTML labels escaped
  and inline JSON protects `</script>`.
- MCP server (`scripts/diagramctl_mcp.py`) is stdio-only and offline.

Caveats for operators: `encode_drawio_url.py` embeds diagram content in a
diagrams.net URL (opening it sends the diagram to that service); `--embed`
inlines third-party SVGs; `--refresh-manifest` is a maintainer-only network
operation.

## Requirements

`python3` for all core workflows. Optional: the draw.io desktop CLI for
native PNG/SVG/PDF export, Graphviz for `autolayout.py`. Check with:

```bash
python3 skills/drawio-skill/scripts/diagramctl.py doctor
```

## Updating

Replace this directory with the matching upstream subdirectory
(`skills/drawio-skill/` in the upstream repo), then re-apply the frontmatter
change above and re-run the security review for the new commit.
