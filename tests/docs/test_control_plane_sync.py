"""Control-plane architecture/docs snapshot synchronization tests."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "docs" / "sync-control-plane-docs.py"


def _run(*args: str):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
    )


def _fixture(tmp_path: Path) -> tuple[Path, Path]:
    source = tmp_path / "control-plane"
    arch = source / "docs" / "domains" / "delivery" / "control-plane"
    (arch / "architecture").mkdir(parents=True)
    (arch / "architecture" / "L1.md").write_text(
        "# L1\n\nSidecar [`system.arch.yaml`](../../../../../system.arch.yaml).\n\n"
        "```mermaid\nflowchart TD\n  A --> B\n```\n",
        encoding="utf-8",
    )
    (arch / "index.md").write_text(
        "# Control plane\n\n[overview](architecture/overview.md) "
        "[plan](../../../../planning/control-plane-plan.md) "
        "[decisions](../../../../decisions.md)\n",
        encoding="utf-8",
    )
    (arch / "architecture" / "overview.md").write_text(
        "# Overview\n\n[sidecar](../../../../../system.arch.yaml) "
        "[plan](../../../../planning/control-plane-plan.md) "
        "[decisions](../../../../decisions.md)\n",
        encoding="utf-8",
    )
    (arch / "operations" / "runbooks").mkdir(parents=True)
    (arch / "operations" / "runbooks" / "README.md").write_text("# Runbooks\n", encoding="utf-8")
    (arch / "security").mkdir(parents=True)
    (arch / "security" / "threat-model.md").write_text(
        "# Threat model\n\n[plan](../../../../planning/control-plane-plan.md)\n",
        encoding="utf-8",
    )
    (source / "docs" / "planning").mkdir(parents=True)
    (source / "docs" / "planning" / "control-plane-plan.md").write_text(
        "# Plan\n\n[architecture](../domains/delivery/control-plane/architecture/overview.md) "
        "[decisions](../decisions.md) [tickets](tickets.md)\n",
        encoding="utf-8",
    )
    (source / "docs" / "planning" / "tickets.md").write_text("# Tickets\n", encoding="utf-8")
    (source / "docs" / "decisions.md").write_text("# Decisions\n", encoding="utf-8")
    (source / "system.arch.yaml").write_text("schema_version: '1.0'\n", encoding="utf-8")
    target = tmp_path / "target"
    return source, target


def test_sync_copies_selected_docs_rewrites_links_and_checks(tmp_path):
    source, target = _fixture(tmp_path)
    result = _run("--source", str(source), "--target", str(target))
    assert result.returncode == 0, result.stderr

    manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["snapshot"] == "control-plane"
    assert "architecture/L1.md" in manifest["files"]
    assert (target / "system.arch.yaml").is_file()
    assert (target / "decisions.md").is_file()
    assert (target / "planning" / "control-plane-plan.md").is_file()
    assert (target / "security" / "threat-model.md").is_file()
    assert (target / "operations" / "runbooks" / "README.md").is_file()

    l1 = (target / "architecture" / "L1.md").read_text(encoding="utf-8")
    assert "../system.arch.yaml" in l1
    assert "../../../../../system.arch.yaml" not in l1
    overview = (target / "architecture" / "overview.md").read_text(encoding="utf-8")
    assert "../planning/control-plane-plan.md" in overview
    assert "../../../../planning" not in overview
    index = (target / "index.md").read_text(encoding="utf-8")
    assert "planning/control-plane-plan.md" in index
    assert "decisions.md" in index
    plan = (target / "planning" / "control-plane-plan.md").read_text(encoding="utf-8")
    assert "../architecture/overview.md" in plan
    assert "../domains/delivery/control-plane" not in plan

    check = _run("--source", str(source), "--target", str(target), "--check")
    assert check.returncode == 0, check.stderr

    (source / "docs" / "domains" / "delivery" / "control-plane" / "security"
     / "threat-model.md").write_text("# Changed threat model\n", encoding="utf-8")
    stale = _run("--source", str(source), "--target", str(target), "--check")
    assert stale.returncode != 0
    assert "stale" in (stale.stderr + stale.stdout).lower()
