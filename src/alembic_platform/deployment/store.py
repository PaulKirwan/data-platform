"""Deployment state persistence for immutable versions, deployments and actions.

ArchID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-STORE"
@arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-STORE
@arch-rel: REL-DEPLOYMENT-API-01

MemoryDeploymentStore is used by unit tests and local injection;
PostgresDeploymentStore persists the same records in PostgreSQL for the
reference Deployment API service. Idempotency keys are scoped per project and
environment and reject conflicting request fingerprints.
"""
from __future__ import annotations

import copy
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Mapping

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .engine.errors import ConflictError, NotFoundError


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:16]}"


class MemoryDeploymentStore:
    def __init__(self) -> None:
        self._versions: dict[tuple[str, str], dict[str, Any]] = {}
        self._deployments: dict[str, dict[str, Any]] = {}
        self._idempotency: dict[tuple[str, str, str], str] = {}
        self._actions: list[dict[str, Any]] = []
        self._audit: list[dict[str, Any]] = []
        self._order: list[str] = []

    # Versions -----------------------------------------------------------
    def save_version(
        self,
        *,
        project_id: str,
        version: str,
        desired_state: Mapping[str, Any],
        sha256: str,
        metadata: Mapping[str, Any] | None,
        created_by: str,
    ) -> tuple[dict[str, Any], bool]:
        key = (project_id, version)
        existing = self._versions.get(key)
        if existing is not None:
            if existing["sha256"] != sha256:
                raise ConflictError(
                    "project version already exists with different content"
                )
            return copy.deepcopy(existing), False
        record = {
            "projectId": project_id,
            "version": version,
            "desiredState": copy.deepcopy(dict(desired_state)),
            "sha256": sha256,
            "metadata": copy.deepcopy(dict(metadata or {})),
            "createdBy": created_by,
            "createdAt": _now(),
        }
        self._versions[key] = record
        return copy.deepcopy(record), True

    def get_version(self, project_id: str, version: str) -> dict[str, Any] | None:
        record = self._versions.get((project_id, version))
        return copy.deepcopy(record) if record is not None else None

    # Deployments --------------------------------------------------------
    def get_by_idempotency(
        self, project_id: str, environment: str, idempotency_key: str
    ) -> dict[str, Any] | None:
        deployment_id = self._idempotency.get(
            (project_id, environment, idempotency_key)
        )
        if not deployment_id:
            return None
        record = self._deployments.get(deployment_id)
        return copy.deepcopy(record) if record is not None else None

    def create_deployment(
        self, record: Mapping[str, Any]
    ) -> tuple[dict[str, Any], bool]:
        project_id = str(record["projectId"])
        environment = str(record["environment"])
        key = record.get("idempotencyKey")
        if key:
            existing = self.get_by_idempotency(project_id, environment, str(key))
            if existing is not None:
                if existing.get("requestFingerprint") != record.get(
                    "requestFingerprint"
                ):
                    raise ConflictError(
                        "idempotency key was reused with a different request"
                    )
                return existing, True
        deployment_id = _new_id("pdep")
        now = _now()
        saved = copy.deepcopy(dict(record))
        saved.update(
            {
                "id": deployment_id,
                "createdAt": now,
                "updatedAt": now,
            }
        )
        self._deployments[deployment_id] = saved
        self._order.append(deployment_id)
        if key:
            self._idempotency[(project_id, environment, str(key))] = deployment_id
        return copy.deepcopy(saved), False

    def get_deployment(self, deployment_id: str) -> dict[str, Any] | None:
        record = self._deployments.get(deployment_id)
        return copy.deepcopy(record) if record is not None else None

    def update_deployment(self, deployment_id: str, **fields: Any) -> dict[str, Any]:
        record = self._deployments.get(deployment_id)
        if record is None:
            raise NotFoundError(f"deployment {deployment_id!r} not found")
        record.update(copy.deepcopy(fields))
        record["updatedAt"] = _now()
        return copy.deepcopy(record)

    def latest_applied_deployment(
        self,
        *,
        project_id: str,
        workspace_id: str,
        environment: str,
        exclude_deployment_id: str | None = None,
    ) -> dict[str, Any] | None:
        for deployment_id in reversed(self._order):
            if deployment_id == exclude_deployment_id:
                continue
            record = self._deployments.get(deployment_id)
            if (
                record
                and record.get("projectId") == project_id
                and record.get("workspaceId") == workspace_id
                and record.get("environment") == environment
                and record.get("action") == "apply"
                and record.get("status") == "applied"
            ):
                return copy.deepcopy(record)
        return None

    def list_applied_deployments(
        self,
        *,
        project_id: str,
        workspace_id: str,
        environment: str,
        exclude_deployment_id: str | None = None,
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for deployment_id in reversed(self._order):
            if deployment_id == exclude_deployment_id:
                continue
            record = self._deployments.get(deployment_id)
            if (
                record
                and record.get("projectId") == project_id
                and record.get("workspaceId") == workspace_id
                and record.get("environment") == environment
                and record.get("action") == "apply"
                and record.get("status") == "applied"
            ):
                results.append(copy.deepcopy(record))
        return results

    # Actions ------------------------------------------------------------
    def record_action(self, record: Mapping[str, Any]) -> dict[str, Any]:
        saved = copy.deepcopy(dict(record))
        saved["id"] = _new_id("pact")
        saved["createdAt"] = _now()
        self._actions.append(saved)
        return copy.deepcopy(saved)

    def list_actions(self, deployment_id: str) -> list[dict[str, Any]]:
        return [
            copy.deepcopy(item)
            for item in self._actions
            if item.get("deploymentId") == deployment_id
        ]

    # Audit --------------------------------------------------------------
    def record_audit(self, event: Mapping[str, Any]) -> dict[str, Any]:
        saved = copy.deepcopy(dict(event))
        saved["id"] = _new_id("paud")
        saved["occurredAt"] = _now()
        self._audit.append(saved)
        return copy.deepcopy(saved)

    def list_audit_events(self, limit: int = 200) -> list[dict[str, Any]]:
        return copy.deepcopy(self._audit[-limit:])


class PostgresDeploymentStore:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def _connect(self):
        return psycopg.connect(self.dsn, row_factory=dict_row)

    def ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS deployment_project_versions (
                    project_id text NOT NULL,
                    version text NOT NULL,
                    desired_state jsonb NOT NULL,
                    sha256 text NOT NULL,
                    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
                    created_by text NOT NULL,
                    created_at timestamptz NOT NULL DEFAULT now(),
                    PRIMARY KEY (project_id, version)
                );
                CREATE TABLE IF NOT EXISTS deployment_records (
                    id text PRIMARY KEY,
                    project_id text NOT NULL,
                    workspace_id text NOT NULL,
                    environment text NOT NULL,
                    action text NOT NULL,
                    status text NOT NULL,
                    plan_hash text NOT NULL,
                    summary text NOT NULL DEFAULT '',
                    steps jsonb NOT NULL DEFAULT '[]'::jsonb,
                    plan jsonb NOT NULL DEFAULT '{}'::jsonb,
                    resolved_state jsonb NOT NULL DEFAULT '{}'::jsonb,
                    desired_state jsonb,
                    version_ref text,
                    source jsonb NOT NULL DEFAULT '{}'::jsonb,
                    idempotency_key text,
                    request_fingerprint text NOT NULL,
                    result jsonb NOT NULL DEFAULT '{}'::jsonb,
                    error text,
                    created_by text NOT NULL DEFAULT '',
                    created_at timestamptz NOT NULL DEFAULT now(),
                    updated_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE UNIQUE INDEX IF NOT EXISTS deployment_records_idempotency_idx
                    ON deployment_records (project_id, environment, idempotency_key)
                    WHERE idempotency_key IS NOT NULL;
                CREATE TABLE IF NOT EXISTS deployment_actions (
                    id bigserial PRIMARY KEY,
                    deployment_id text NOT NULL REFERENCES deployment_records(id) ON DELETE CASCADE,
                    step_id text NOT NULL,
                    asset_id text NOT NULL,
                    operation text NOT NULL,
                    status text NOT NULL,
                    before_state jsonb,
                    after_state jsonb,
                    executed_as text NOT NULL DEFAULT '',
                    error text,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS deployment_audit_events (
                    seq bigserial PRIMARY KEY,
                    event_id text NOT NULL UNIQUE,
                    occurred_at timestamptz NOT NULL DEFAULT now(),
                    action text NOT NULL,
                    project_id text NOT NULL DEFAULT '',
                    environment text NOT NULL DEFAULT '',
                    deployment_id text,
                    outcome text NOT NULL DEFAULT 'success',
                    actor text NOT NULL DEFAULT '',
                    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
                );
                """
            )
            conn.commit()

    @staticmethod
    def _iso(value: Any) -> Any:
        if isinstance(value, datetime):
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        return value

    def _deployment_record(self, row: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "id": row["id"],
            "projectId": row["project_id"],
            "workspaceId": row["workspace_id"],
            "environment": row["environment"],
            "action": row["action"],
            "status": row["status"],
            "planHash": row["plan_hash"],
            "summary": row["summary"],
            "steps": list(row.get("steps") or []),
            "plan": dict(row.get("plan") or {}),
            "resolvedState": dict(row.get("resolved_state") or {}),
            "desiredState": row.get("desired_state"),
            "versionRef": row.get("version_ref"),
            "source": dict(row.get("source") or {}),
            "idempotencyKey": row.get("idempotency_key"),
            "requestFingerprint": row.get("request_fingerprint"),
            "result": dict(row.get("result") or {}),
            "error": row.get("error"),
            "createdBy": row.get("created_by") or "",
            "createdAt": self._iso(row.get("created_at")),
            "updatedAt": self._iso(row.get("updated_at")),
        }

    def save_version(
        self,
        *,
        project_id: str,
        version: str,
        desired_state: Mapping[str, Any],
        sha256: str,
        metadata: Mapping[str, Any] | None,
        created_by: str,
    ) -> tuple[dict[str, Any], bool]:
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT * FROM deployment_project_versions "
                "WHERE project_id = %s AND version = %s",
                (project_id, version),
            ).fetchone()
            if existing is not None:
                if existing["sha256"] != sha256:
                    raise ConflictError(
                        "project version already exists with different content"
                    )
                return {
                    "projectId": existing["project_id"],
                    "version": existing["version"],
                    "desiredState": existing["desired_state"],
                    "sha256": existing["sha256"],
                    "metadata": existing["metadata"] or {},
                    "createdBy": existing["created_by"],
                    "createdAt": self._iso(existing["created_at"]),
                }, False
            row = conn.execute(
                """
                INSERT INTO deployment_project_versions (
                    project_id, version, desired_state, sha256, metadata, created_by
                ) VALUES (%s, %s, %s, %s, %s, %s) RETURNING *
                """,
                (
                    project_id,
                    version,
                    Jsonb(dict(desired_state)),
                    sha256,
                    Jsonb(dict(metadata or {})),
                    created_by,
                ),
            ).fetchone()
            conn.commit()
            assert row is not None
            return {
                "projectId": row["project_id"],
                "version": row["version"],
                "desiredState": row["desired_state"],
                "sha256": row["sha256"],
                "metadata": row["metadata"] or {},
                "createdBy": row["created_by"],
                "createdAt": self._iso(row["created_at"]),
            }, True

    def get_version(self, project_id: str, version: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM deployment_project_versions "
                "WHERE project_id = %s AND version = %s",
                (project_id, version),
            ).fetchone()
        if row is None:
            return None
        return {
            "projectId": row["project_id"],
            "version": row["version"],
            "desiredState": row["desired_state"],
            "sha256": row["sha256"],
            "metadata": row["metadata"] or {},
            "createdBy": row["created_by"],
            "createdAt": self._iso(row["created_at"]),
        }

    def get_by_idempotency(
        self, project_id: str, environment: str, idempotency_key: str
    ) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM deployment_records WHERE project_id = %s "
                "AND environment = %s AND idempotency_key = %s",
                (project_id, environment, idempotency_key),
            ).fetchone()
        return self._deployment_record(row) if row is not None else None

    def create_deployment(
        self, record: Mapping[str, Any]
    ) -> tuple[dict[str, Any], bool]:
        project_id = str(record["projectId"])
        environment = str(record["environment"])
        key = record.get("idempotencyKey")
        with self._connect() as conn:
            if key:
                existing = conn.execute(
                    "SELECT * FROM deployment_records WHERE project_id = %s "
                    "AND environment = %s AND idempotency_key = %s",
                    (project_id, environment, key),
                ).fetchone()
                if existing is not None:
                    saved = self._deployment_record(existing)
                    if saved.get("requestFingerprint") != record.get(
                        "requestFingerprint"
                    ):
                        raise ConflictError(
                            "idempotency key was reused with a different request"
                        )
                    return saved, True
            deployment_id = _new_id("pdep")
            row = conn.execute(
                """
                INSERT INTO deployment_records (
                    id, project_id, workspace_id, environment, action, status,
                    plan_hash, summary, steps, plan, resolved_state, desired_state,
                    version_ref, source, idempotency_key, request_fingerprint,
                    result, error, created_by
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                ) RETURNING *
                """,
                (
                    deployment_id,
                    project_id,
                    str(record.get("workspaceId") or ""),
                    environment,
                    str(record["action"]),
                    str(record.get("status") or "planned"),
                    str(record.get("planHash") or ""),
                    str(record.get("summary") or ""),
                    Jsonb(list(record.get("steps") or [])),
                    Jsonb(dict(record.get("plan") or {})),
                    Jsonb(dict(record.get("resolvedState") or {})),
                    Jsonb(record["desiredState"]) if record.get("desiredState") is not None else None,
                    record.get("versionRef"),
                    Jsonb(dict(record.get("source") or {})),
                    record.get("idempotencyKey"),
                    str(record.get("requestFingerprint") or ""),
                    Jsonb(dict(record.get("result") or {})),
                    record.get("error"),
                    str(record.get("createdBy") or ""),
                ),
            ).fetchone()
            conn.commit()
            assert row is not None
            return self._deployment_record(row), False

    def get_deployment(self, deployment_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM deployment_records WHERE id = %s", (deployment_id,)
            ).fetchone()
        return self._deployment_record(row) if row is not None else None

    def update_deployment(self, deployment_id: str, **fields: Any) -> dict[str, Any]:
        mapping = {
            "status": ("status", False),
            "planHash": ("plan_hash", False),
            "summary": ("summary", False),
            "steps": ("steps", True),
            "plan": ("plan", True),
            "resolvedState": ("resolved_state", True),
            "result": ("result", True),
            "error": ("error", False),
        }
        assignments: list[str] = []
        params: list[Any] = []
        for key, value in fields.items():
            if key not in mapping:
                continue
            column, is_json = mapping[key]
            assignments.append(f"{column} = %s")
            params.append(Jsonb(value) if is_json and isinstance(value, (dict, list)) else value)
        assignments.append("updated_at = now()")
        params.append(deployment_id)
        with self._connect() as conn:
            row = conn.execute(
                f"UPDATE deployment_records SET {', '.join(assignments)} "
                "WHERE id = %s RETURNING *",
                params,
            ).fetchone()
            conn.commit()
            if row is None:
                raise NotFoundError(f"deployment {deployment_id!r} not found")
            return self._deployment_record(row)

    def latest_applied_deployment(
        self,
        *,
        project_id: str,
        workspace_id: str,
        environment: str,
        exclude_deployment_id: str | None = None,
    ) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM deployment_records
                WHERE project_id = %s AND workspace_id = %s AND environment = %s
                  AND action = 'apply' AND status = 'applied'
                  AND (%s::text IS NULL OR id <> %s)
                ORDER BY created_at DESC, id DESC LIMIT 1
                """,
                (project_id, workspace_id, environment, exclude_deployment_id, exclude_deployment_id),
            ).fetchone()
        return self._deployment_record(row) if row is not None else None

    def list_applied_deployments(
        self,
        *,
        project_id: str,
        workspace_id: str,
        environment: str,
        exclude_deployment_id: str | None = None,
    ) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM deployment_records
                WHERE project_id = %s AND workspace_id = %s AND environment = %s
                  AND action = 'apply' AND status = 'applied'
                  AND (%s::text IS NULL OR id <> %s)
                ORDER BY created_at DESC, id DESC
                """,
                (
                    project_id,
                    workspace_id,
                    environment,
                    exclude_deployment_id,
                    exclude_deployment_id,
                ),
            ).fetchall()
        return [self._deployment_record(row) for row in rows]

    def record_action(self, record: Mapping[str, Any]) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                """
                INSERT INTO deployment_actions (
                    deployment_id, step_id, asset_id, operation, status,
                    before_state, after_state, executed_as, error
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (
                    record["deploymentId"],
                    record["stepId"],
                    record["assetId"],
                    record["operation"],
                    record["status"],
                    Jsonb(record["beforeState"]) if record.get("beforeState") is not None else None,
                    Jsonb(record["afterState"]) if record.get("afterState") is not None else None,
                    record.get("executedAs", ""),
                    record.get("error"),
                ),
            ).fetchone()
            conn.commit()
            assert row is not None
            return {
                "id": str(row["id"]),
                "deploymentId": row["deployment_id"],
                "stepId": row["step_id"],
                "assetId": row["asset_id"],
                "operation": row["operation"],
                "status": row["status"],
                "beforeState": row["before_state"],
                "afterState": row["after_state"],
                "executedAs": row["executed_as"],
                "error": row["error"],
                "createdAt": self._iso(row["created_at"]),
            }

    def list_actions(self, deployment_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM deployment_actions WHERE deployment_id = %s ORDER BY id",
                (deployment_id,),
            ).fetchall()
        return [
            {
                "id": str(row["id"]),
                "deploymentId": row["deployment_id"],
                "stepId": row["step_id"],
                "assetId": row["asset_id"],
                "operation": row["operation"],
                "status": row["status"],
                "beforeState": row["before_state"],
                "afterState": row["after_state"],
                "executedAs": row["executed_as"],
                "error": row["error"],
                "createdAt": self._iso(row["created_at"]),
            }
            for row in rows
        ]

    def record_audit(self, event: Mapping[str, Any]) -> dict[str, Any]:
        event_id = _new_id("pevt")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO deployment_audit_events (
                    event_id, action, project_id, environment, deployment_id,
                    outcome, actor, metadata
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    event_id,
                    event["action"],
                    str(event.get("projectId") or ""),
                    str(event.get("environment") or ""),
                    event.get("deploymentId"),
                    str(event.get("outcome") or "success"),
                    str(event.get("actor") or ""),
                    Jsonb(dict(event.get("metadata") or {})),
                ),
            )
            conn.commit()
        return {**dict(event), "id": event_id}

    def list_audit_events(self, limit: int = 200) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM deployment_audit_events ORDER BY seq DESC LIMIT %s",
                (limit,),
            ).fetchall()
        events = []
        for row in reversed(rows):
            events.append(
                {
                    "id": row["event_id"],
                    "action": row["action"],
                    "projectId": row["project_id"],
                    "environment": row["environment"],
                    "deploymentId": row["deployment_id"],
                    "outcome": row["outcome"],
                    "actor": row["actor"],
                    "metadata": row["metadata"] or {},
                    "occurredAt": self._iso(row["occurred_at"]),
                }
            )
        return events
