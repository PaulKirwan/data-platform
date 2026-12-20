#!/usr/bin/env python3
"""Scaffold or update a D4 project.

Scaffold:
    python3 tools/d4_init.py --target /path/to/project
    python3 tools/d4_init.py --target . --force

Update only the vendored tooling (never project-owned files):
    python3 tools/d4_init.py --update /path/to/project
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / "templates" / "d4-manifest.yaml"
SKILL_PREFIXES = ("skills/", ".agents/skills/", ".opencode/skills/", ".claude/skills/")


def copy_file(src: Path, dst: Path, force: bool) -> tuple[bool, bool]:
    """Copy one file. Returns (copied, skipped_existing)."""
    if not src.is_file():
        return False, False
    if dst.exists() and not force:
        return False, True
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True, False


def copy_tree(src: Path, dst: Path, force: bool) -> tuple[int, int]:
    copied = skipped = 0
    if not src.is_dir():
        return copied, skipped
    for path in sorted(src.rglob("*")):
        if path.is_file():
            ok, skipped_existing = copy_file(path, dst / path.relative_to(src), force)
            copied += int(ok)
            skipped += int(skipped_existing)
    return copied, skipped


def load_manifest() -> dict[str, Any]:
    if not MANIFEST.exists():
        raise FileNotFoundError(f"manifest not found: {MANIFEST}")
    data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError(f"manifest is not a mapping: {MANIFEST}")
    return data


def copy_entry(src: Path, dst: Path, force: bool,
               label: str) -> tuple[int, int, bool]:
    """Copy a file or tree. Returns (copied, skipped, changed)."""
    if src.is_dir():
        c, s = copy_tree(src, dst, force)
        return c, s, c > 0
    if src.is_file():
        ok, skip = copy_file(src, dst, force)
        return int(ok), int(skip), ok
    print(f"WARN missing path: {label}", file=sys.stderr)
    return 0, 0, False


def copy_tooling(target: Path, force: bool, no_skill: bool,
                 verbose: bool = False) -> tuple[int, int]:
    manifest = load_manifest()
    copied = skipped = 0
    for relative in manifest.get("tooling", []) or []:
        if no_skill and str(relative).startswith(SKILL_PREFIXES):
            continue
        c, s, changed = copy_entry(
            REPO_ROOT / str(relative), target / str(relative), force, str(relative)
        )
        copied += c
        skipped += s
        if verbose:
            print(("UPDATED " if changed else "KEPT    ") + str(relative))
    return copied, skipped


def copy_harnesses(target: Path, force: bool, no_skill: bool,
                   all_harnesses: bool, verbose: bool = False) -> tuple[int, int]:
    manifest = load_manifest()
    copied = skipped = 0
    for entry in manifest.get("harnesses", []) or []:
        if not isinstance(entry, dict):
            print(f"WARN invalid harness entry: {entry!r}", file=sys.stderr)
            continue
        source = entry.get("source")
        destination = entry.get("destination")
        if not source or not destination:
            print(f"WARN harness entry needs source and destination: {entry!r}",
                  file=sys.stderr)
            continue
        if not all_harnesses and not entry.get("default", False):
            continue
        if no_skill and str(destination).startswith(SKILL_PREFIXES):
            continue
        c, s, changed = copy_entry(
            REPO_ROOT / str(source), target / str(destination), force,
            str(source),
        )
        copied += c
        skipped += s
        if verbose:
            print(("UPDATED " if changed else "KEPT    ") +
                  f"{destination} <- {source}")
    return copied, skipped


def apply_docs_dir(target: Path, docs_dir: str) -> None:
    """Move the scaffold docs directory and update text references."""
    if docs_dir == "docs":
        return
    source = target / "docs"
    destination = target / docs_dir
    if source.is_dir():
        if destination.exists():
            print(f"WARN docs destination already exists: {destination}",
                  file=sys.stderr)
        else:
            source.rename(destination)
    for relative in (
        "README.md",
        "AGENTS.md",
        f"{docs_dir}/architecture/README.md",
    ):
        path = target / relative
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            path.write_text(
                text.replace("docs/", f"{docs_dir}/"), encoding="utf-8"
            )
    config = target / "d4.config.yaml"
    if config.is_file():
        text = config.read_text(encoding="utf-8")
        text = re.sub(r"(?m)^docs_dir:.*$", f"docs_dir: {docs_dir}", text)
        config.write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="d4-init",
        description="Scaffold a new D4 project or update its vendored tooling.",
    )
    parser.add_argument(
        "target_pos",
        nargs="?",
        default=None,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--target",
        default=None,
        help="target project directory (default: current directory)",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="refresh only tooling; never overwrite scaffold-once project files",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite existing files during initial scaffold",
    )
    parser.add_argument(
        "--no-skill",
        action="store_true",
        help="do not install or update the D4 agent skill",
    )
    parser.add_argument(
        "--all-harnesses",
        action="store_true",
        help="also install the optional long-tail agent-harness rules",
    )
    parser.add_argument(
        "--docs-dir",
        default="docs",
        help="generated documentation root (default: docs; use .d4-docs to isolate)",
    )
    args = parser.parse_args(argv)
    docs_dir = args.docs_dir.strip()
    docs_parts = Path(docs_dir).parts
    if (
        not docs_dir
        or Path(docs_dir).is_absolute()
        or len(docs_parts) != 1
        or docs_parts[0] in (".", "..")
    ):
        print("error: --docs-dir must be a single relative directory name",
              file=sys.stderr)
        return 2

    target_value = args.target or args.target_pos or "."
    target = Path(target_value).expanduser().resolve()
    if target.exists() and not target.is_dir():
        print(f"[ERROR] target is not a directory: {target}", file=sys.stderr)
        return 2
    if args.update and not target.is_dir():
        print(f"[ERROR] --update target does not exist: {target}", file=sys.stderr)
        return 2
    target.mkdir(parents=True, exist_ok=True)

    try:
        manifest = load_manifest()
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"[ERROR] cannot read manifest: {exc}", file=sys.stderr)
        return 2

    if args.update:
        print(f"D4 project update at {target}")
        print(f"  manifest version: {manifest.get('version', 'unknown')}")
        copied, skipped = copy_tooling(target, force=True,
                                       no_skill=args.no_skill, verbose=True)
        h_copied, h_skipped = copy_harnesses(
            target, force=True, no_skill=args.no_skill,
            all_harnesses=args.all_harnesses, verbose=True,
        )
        copied += h_copied
        skipped += h_skipped
        print(f"  files updated: {copied}")
        if skipped:
            print(f"  files already current: {skipped}")
        print("\nLeft untouched (scaffold-once/project-owned):")
        for relative in manifest.get("scaffold_once", []) or []:
            print(f"  {relative}")
        print("\nReview and commit the tooling update; re-run scripts/d4/compile-all.py")
        print("if the sidecar/tool contracts changed.")
        return 0

    copied = skipped = 0

    # Project starter: sidecar, AGENTS.md, docs/architecture, CI, placeholders.
    c, s = copy_tree(REPO_ROOT / "templates" / "project", target, args.force)
    copied += c
    skipped += s
    apply_docs_dir(target, docs_dir)

    # Document workflow templates.
    c, s = copy_tree(
        REPO_ROOT / "templates" / "documents",
        target / "templates" / "documents",
        args.force,
    )
    copied += c
    skipped += s

    # Vendored tooling and skill from the manifest.
    c, s = copy_tooling(target, force=args.force, no_skill=args.no_skill)
    copied += c
    skipped += s

    # Default harness wrappers; optional long-tail rules with --all-harnesses.
    c, s = copy_harnesses(
        target, force=args.force, no_skill=args.no_skill,
        all_harnesses=args.all_harnesses,
    )
    copied += c
    skipped += s

    print(f"D4 project scaffolded at {target}")
    print(f"  manifest version: {manifest.get('version', 'unknown')}")
    print(f"  files copied: {copied}")
    if skipped:
        print(f"  existing files kept: {skipped} (use --force to overwrite)")
    print("\nNext steps:")
    print("  1. Replace the placeholders in system.arch.yaml.")
    print("  2. Compile every view with scripts/d4/compile-all.py --arch system.arch.yaml.")
    print("  3. Run d4_linter.py against src/, tests/, and iac/.")
    print("     Add one --src/--iac per source and IaC root (e.g. --src apps --iac compose).")
    print("\nTo refresh vendored tooling later:")
    print("  python3 tools/d4_init.py --update .   # from a D4 checkout")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
