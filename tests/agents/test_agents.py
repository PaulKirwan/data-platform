"""Agent capability tests: docs grounding, Spark SQL guardrails, evaluation.

Integration checks for these relationships run in ``compose/verify/serving/verify-apps.sh``:

Test_REL_AGENTS_DOCS_01_Behaviour — tools ground in docs MCP before acting
Test_REL_AGENTS_SPARK_01_Behaviour — read-only Spark SQL tool with limits/audit
Test_REL_AGENTS_KAFKA_02_Behaviour — evaluator consumes the alerts findings stream
Test_REL_AGENTS_UC_01_Behaviour — evaluator reads obs.audit telemetry via UC
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from alembic_platform.agents import evaluate, spark_sql  # noqa: E402


def test_evaluate_findings_scores_true_false_positives_and_negatives() -> None:
    findings = [
        {"check": "catalog_reachable", "status": "FAIL"},
        {"check": "semantic_bindings", "status": "ok"},
        {"check": "stream_freshness", "status": "FAIL"},
    ]
    result = evaluate.evaluate_findings(findings, ["catalog_reachable"])
    assert result["raised"] == ["catalog_reachable", "stream_freshness"]
    assert result["true_positives"] == ["catalog_reachable"]
    assert result["false_positives"] == ["stream_freshness"]
    assert result["false_negatives"] == []
    assert result["score"] == 1.0

    baseline = evaluate.evaluate_findings(findings, [])
    assert baseline["score"] == 1.0
    assert baseline["false_positives"] == ["catalog_reachable", "stream_freshness"]


def test_recorded_incident_catalog_covers_checks() -> None:
    incidents = evaluate.load_incidents()
    assert {"INC-HEALTHY-01", "INC-CATALOG-01", "INC-SEMANTIC-01",
            "INC-STREAM-01"} <= set(incidents)
    assert incidents["INC-HEALTHY-01"]["expected_failures"] == []
    assert incidents["INC-CATALOG-01"]["expected_failures"] == ["catalog_reachable"]


@pytest.mark.parametrize(
    "statement",
    [
        "SELECT COUNT(*) FROM unity.kappa.trips",
        "WITH x AS (SELECT 1) SELECT * FROM x",
        "SHOW TABLES IN unity.kappa",
        "DESCRIBE TABLE unity.kappa.trips",
        "EXPLAIN SELECT * FROM unity.kappa.trips",
        "SELECT 'DROP TABLE nope' AS literal_text",
    ],
)
def test_read_only_sql_allows_select_and_metadata(statement: str) -> None:
    assert spark_sql.validate_read_only_sql(statement)


@pytest.mark.parametrize(
    "statement",
    [
        "DROP TABLE unity.kappa.trips",
        "INSERT INTO unity.kappa.trips VALUES (1)",
        "UPDATE unity.kappa.trips SET vendor_id = 1",
        "CREATE TABLE unity.kappa.x (id INT)",
        "SET spark.sql.catalog.unity.token = 'x'",
        "SELECT 1; DROP TABLE unity.kappa.trips",
        "SELECT * FROM unity.kappa.trips; SELECT 1",
        "WITH x AS (SELECT 1) DELETE FROM unity.kappa.trips",
    ],
)
def test_read_only_sql_rejects_mutating_statements(statement: str) -> None:
    with pytest.raises(ValueError):
        spark_sql.validate_read_only_sql(statement)


def test_evaluation_report_shape_smoke(tmp_path: Path) -> None:
    # Ensure the report writer can serialize the incident shape used by the CLI.
    incidents = evaluate.load_incidents()
    report = {
        "incident": incidents["INC-HEALTHY-01"],
        "evaluation": evaluate.evaluate_findings([], []),
        "telemetry": {"table": "obs.audit", "sample_rows": 0, "sample": []},
    }
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report, default=str), encoding="utf-8")
    loaded = json.loads(path.read_text(encoding="utf-8"))
    assert loaded["telemetry"]["table"] == "obs.audit"
