#!/usr/bin/env python3
"""Synchronize the control-plane documentation snapshot into the central site.

The control-plane repository remains the source of truth for its D4 sidecar,
generated architecture artifacts and hand-written domain docs. This script
builds a deterministic, checked-in snapshot under
``docs/domains/delivery/control-plane/`` so the data-platform documentation
site build stays self-contained (including in Docker/CI).

It copies:

- hand-written control-plane domain docs (index, operations/runbooks, security,
  standards);
- D4-generated architecture artifacts and rendered SVGs;
- decisions and planning markdown for context;
- the control-plane sidecar for provenance/reference.

Repository-relative links are rewritten so they resolve inside the snapshot.
A provenance manifest records hashes of every generated file. Use ``--check``
to fail when the snapshot is stale relative to the source repository.

Usage:
    python3 scripts/docs/sync-control-plane-docs.py \
      --source ../data-platform-control-plane \
      --target docs/domains/delivery/control-plane
    python3 scripts/docs/sync-control-plane-docs.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT.parent / "data-platform-control-plane"
DEFAULT_TARGET = ROOT / "docs" / "domains" / "delivery" / "control-plane"
SNAPSHOT_DOMAIN = "delivery/control-plane"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git_commit(source: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(source), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def _collect_source_files(source: Path) -> dict[str, Path]:
    """Return target-relative paths mapped to source files."""
    domain = source / "docs" / "domains" / "delivery" / "control-plane"
    if not domain.is_dir():
        raise SystemExit(
            f"control-plane domain docs not found: {domain}; "
            "expected docs/domains/delivery/control-plane/"
        )
    files: dict[str, Path] = {}
    for path in sorted(domain.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            files[path.relative_to(domain).as_posix()] = path
    for src, rel in (
        (source / "docs" / "decisions.md", "decisions.md"),
        (source / "system.arch.yaml", "system.arch.yaml"),
    ):
        if not src.is_file():
            raise SystemExit(f"required control-plane source file missing: {src}")
        files[rel] = src
    planning = source / "docs" / "planning"
    for name in (
        "control-plane-plan.md",
        "tasks-control-plane.md",
        "progress-control-plane.md",
        "tickets.md",
    ):
        path = planning / name
        if path.is_file():
            files[f"planning/{name}"] = path
    return files


def _rewrite_text(rel: str, text: str, file_count: int = 0) -> str:
    target_file_dir = Path(rel).parent
    root_relative = os.path.relpath(Path("."), target_file_dir).replace(os.sep, "/")
    if root_relative == ".":
        root_relative = ""
    def rel_to(target: str) -> str:
        result = os.path.relpath(Path(target), target_file_dir).replace(os.sep, "/")
        return result

    sidecar = rel_to("system.arch.yaml")
    decisions = rel_to("decisions.md")
    planning_dir = rel_to("planning")
    replacements = [
        ("../../../../../system.arch.yaml", sidecar),
        ("../../../../decisions.md", decisions),
        ("../../../../planning/", planning_dir.rstrip("/") + "/"),
        ("../../../decisions.md", decisions),
        ("../../../planning/", planning_dir.rstrip("/") + "/"),
        ("../../system.arch.yaml", sidecar),
    ]
    # Planning docs link to the repository-level architecture path; rewrite to
    # the snapshot-relative architecture path.
    if rel.startswith("planning/"):
        replacements.extend([
            ("../domains/delivery/control-plane/", "../"),
            ("../architecture/overview.md", "../architecture/overview.md"),
        ])
        # In planning docs, decisions.md remains one level up and is already
        # correct; sidecar root reference is rewritten above.
    for old, new in replacements:
        text = text.replace(old, new)
    return text


def _expected_files(source: Path) -> dict[str, bytes]:
    expected: dict[str, bytes] = {}
    for rel, path in _collect_source_files(source).items():
        raw = path.read_bytes()
        if rel.endswith(".md"):
            text = raw.decode("utf-8")
            text = _rewrite_text(rel, text)
            expected[rel] = text.encode("utf-8")
        else:
            expected[rel] = raw
    manifest = {
        "snapshot": "control-plane",
        "source_domain": SNAPSHOT_DOMAIN,
        "source_repository": source.name,
        "source_commit": _git_commit(source),
        "files": {
            rel: _sha256(data) for rel, data in sorted(expected.items())
        },
    }
    expected["manifest.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    return expected


def sync(source: Path, target: Path) -> int:
    expected = _expected_files(source)
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    for rel, data in expected.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(
        f"CONTROL-PLANE-DOCS-SYNC-OK files={len(expected) - 1} target={target}"
    )
    return 0


def check(source: Path, target: Path) -> int:
    expected = _expected_files(source)
    problems: list[str] = []
    if not target.is_dir():
        print(f"control-plane docs snapshot missing: {target}", file=sys.stderr)
        return 1
    actual = {
        p.relative_to(target).as_posix(): p
        for p in target.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    expected_names = set(expected)
    actual_names = set(actual)
    for missing in sorted(expected_names - actual_names):
        problems.append(f"missing: {missing}")
    for extra in sorted(actual_names - expected_names):
        problems.append(f"unexpected: {extra}")
    for rel in sorted(expected_names & actual_names):
        if actual[rel].read_bytes() != expected[rel]:
            problems.append(f"stale: {rel}")
    # Validate the provenance manifest's file hash map even if formatting
    # changed; the source commit is informational and not a drift trigger.
    if "manifest.json" in actual:
        try:
            manifest = json.loads(actual["manifest.json"].read_text(encoding="utf-8"))
            expected_manifest = json.loads(expected["manifest.json"].decode("utf-8"))
            if manifest.get("files") != expected_manifest["files"]:
                problems.append("stale: manifest.json file hashes")
        except (ValueError, KeyError):
            problems.append("invalid: manifest.json")
    if problems:
        print("CONTROL-PLANE-DOCS-CHECK-FAILED stale snapshot:", file=sys.stderr)
        for problem in problems[:30]:
            print(f"  {problem}", file=sys.stderr)
        if len(problems) > 30:
            print(f"  ... and {len(problems) - 30} more", file=sys.stderr)
        print(
            "Run python3 scripts/docs/sync-control-plane-docs.py to refresh.",
            file=sys.stderr,
        )
        return 1
    print(
        f"CONTROL-PLANE-DOCS-CHECK-OK files={len(expected) - 1} target={target}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sync-control-plane-docs.py")
    parser.add_argument("--source", default=str(DEFAULT_SOURCE))
    parser.add_argument("--target", default=str(DEFAULT_TARGET))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    source = Path(args.source).expanduser().resolve()
    target = Path(args.target).expanduser().resolve()
    if not source.is_dir():
        raise SystemExit(f"control-plane source repository not found: {source}")
    return check(source, target) if args.check else sync(source, target)


if __name__ == "__main__":
    raise SystemExit(main())
