# @arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API
"""Project/environment scoped deployment authorization.

# ArchID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API"

Tokens are verified upstream; this module maps verified claims to explicit
project/environment/action grants and fails closed for cross-project or
cross-environment requests. It supports both the configured principal scope map
and explicit ``deployment_scopes`` claims such as ``orders:develop:plan``.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from alembic_platform.core.authz import AuthError


def _as_set(value: Any) -> set[str]:
    if value is None:
        return set()
    if isinstance(value, str):
        return {value}
    if isinstance(value, (list, tuple, set)):
        return {str(item) for item in value}
    return {str(value)}


class ScopeAuthorizer:
    def __init__(self, rules: Iterable[Mapping[str, Any]] | None = None) -> None:
        self.rules: list[dict[str, Any]] = []
        for rule in rules or []:
            if not isinstance(rule, Mapping) or not rule.get("principal"):
                continue
            self.rules.append(
                {
                    "principal": str(rule["principal"]),
                    "projects": _as_set(rule.get("projects")),
                    "environments": _as_set(rule.get("environments")),
                    "actions": _as_set(rule.get("actions")),
                }
            )

    @staticmethod
    def _principal_ids(claims: Mapping[str, Any]) -> set[str]:
        ids: set[str] = set()
        for key in ("sub", "client_id", "azp"):
            value = claims.get(key)
            if isinstance(value, str) and value:
                ids.add(value)
        ids.update(_as_set(claims.get("aud")))
        ids.discard("")
        return ids

    @staticmethod
    def _claim_scopes(claims: Mapping[str, Any]) -> list[tuple[str, str, str]]:
        raw = claims.get("deployment_scopes")
        if raw is None:
            return []
        values = raw if isinstance(raw, (list, tuple, set)) else [raw]
        parsed: list[tuple[str, str, str]] = []
        for item in values:
            text = str(item).strip()
            if not text:
                continue
            parts = text.split(":")
            if len(parts) == 3:
                parsed.append((parts[0], parts[1], parts[2]))
            elif len(parts) == 2:
                parsed.append((parts[0], parts[1], "*"))
        return parsed

    @staticmethod
    def _matches(value: str, allowed: set[str]) -> bool:
        return "*" in allowed or value in allowed

    def _allowed_by_rules(
        self,
        ids: set[str],
        *,
        project_id: str,
        environment: str | None,
        action: str,
    ) -> bool:
        for rule in self.rules:
            if rule["principal"] not in ids:
                continue
            if not self._matches(project_id, rule["projects"]):
                continue
            if environment is not None and not self._matches(
                environment, rule["environments"]
            ):
                continue
            if not self._matches(action, rule["actions"]):
                continue
            return True
        return False

    def require(
        self,
        claims: Mapping[str, Any],
        *,
        project_id: str,
        environment: str,
        action: str,
    ) -> None:
        ids = self._principal_ids(claims)
        if not ids:
            raise AuthError(403, "deployment token has no principal identity")
        if self._allowed_by_rules(
            ids,
            project_id=project_id,
            environment=environment,
            action=action,
        ):
            return
        for scope_project, scope_env, scope_action in self._claim_scopes(claims):
            if (
                self._matches(project_id, {scope_project})
                and self._matches(environment, {scope_env})
                and self._matches(action, {scope_action})
            ):
                return
        raise AuthError(
            403,
            "deployment token is not authorized for this project/environment/action",
        )

    def require_project(
        self, claims: Mapping[str, Any], *, project_id: str, action: str
    ) -> None:
        ids = self._principal_ids(claims)
        if not ids:
            raise AuthError(403, "deployment token has no principal identity")
        if self._allowed_by_rules(
            ids, project_id=project_id, environment=None, action=action
        ):
            return
        for scope_project, _scope_env, scope_action in self._claim_scopes(claims):
            if self._matches(project_id, {scope_project}) and self._matches(
                action, {scope_action}
            ):
                return
        raise AuthError(
            403, "deployment token is not authorized for this project/action"
        )
