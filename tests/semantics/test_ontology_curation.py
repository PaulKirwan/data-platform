"""Manual ontology curation manifest tests."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from alembic_platform.semantics.ontology import build as ontology_build  # noqa: E402


# Test_REL_ENG_ONTOLOGY_01 — curated Git manifest supplies domain relations.
def test_rel_eng_ontology_01_checked_in_curation_manifest() -> None:
    manifest = ontology_build.load_curation()
    assert manifest["version"] == "1.0"
    assert any(item["id"] == "process:kappa-comparison" for item in manifest["entities"])
    kinds = {item["kind"] for item in manifest["relations"]}
    assert {"compares", "replayed_from", "compared_with"} <= kinds
    entities, relations, _ = ontology_build.curation_records()
    assert len(entities) == len(manifest["entities"])
    assert len(relations) == len(manifest["relations"])


def test_rel_eng_ontology_01_rejects_duplicate_entities(tmp_path: Path) -> None:
    path = tmp_path / "curation.yaml"
    path.write_text(
        """
version: "1.0"
entities:
  - id: "process:one"
    kind: "process"
    name: "One"
  - id: "process:one"
    kind: "process"
    name: "Duplicate"
"""
    )
    with pytest.raises(RuntimeError, match="duplicate curated entity"):
        ontology_build.load_curation(path)


def test_rel_eng_ontology_01_rejects_incomplete_relations(tmp_path: Path) -> None:
    path = tmp_path / "curation.yaml"
    path.write_text(
        """
version: "1.0"
relations:
  - src: "process:one"
    kind: "compares"
"""
    )
    with pytest.raises(RuntimeError, match="missing 'dst'"):
        ontology_build.load_curation(path)


def test_rel_eng_ontology_01_missing_manifest_is_empty(tmp_path: Path) -> None:
    manifest = ontology_build.load_curation(tmp_path / "absent.yaml")
    assert manifest["entities"] == []
    assert manifest["relations"] == []
