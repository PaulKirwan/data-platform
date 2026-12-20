"""FastAPI Platform Deployment API (CNT-DEPLOYMENT.CMP-API).

ArchID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT"
ArchID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API"
@arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT
@arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API
@arch-rel: REL-CICD-DEPLOYMENT-01
@arch-rel: REL-CONTROL-PLANE-DEPLOYMENT-01
@arch-rel: REL-DEPLOYMENT-IDP-01
@arch-rel: REL-DEPLOYMENT-KEYVAULT-01
"""
from __future__ import annotations

import os
import re
from typing import Any, Mapping

import httpx
from fastapi import Body, Depends, FastAPI, Header, Request
from fastapi.responses import JSONResponse

from alembic_platform.core.authz import AuthError, verify_token
from alembic_platform.deployment.engine.errors import (
    ConflictError,
    DomainError,
    NotFoundError,
    ValidationError,
)
from alembic_platform.deployment.engine.runtime import PlatformDeploymentEngine
from alembic_platform.deployment.environments import EnvironmentConfigError, EnvironmentRouter
from alembic_platform.deployment.scopes import ScopeAuthorizer
from alembic_platform.deployment.secrets import HttpSecretBrokerResolver
from alembic_platform.deployment.store import MemoryDeploymentStore, PostgresDeploymentStore
from alembic_platform.core.telemetry import install_fastapi

SERVICE_NAME = "deployment-api"
ARCH_ID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API"
VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
PLAN_HASH_RE = re.compile(r"^[0-9a-f]{64}$")
ENVIRONMENTS = ("develop", "uat", "production")
ACTIONS = ("plan", "apply", "rollback")


def _error(status: int, code: str, message: str, details: Any | None = None) -> JSONResponse:
    error: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return JSONResponse(status_code=status, content={"error": error})


def _validate_source(source: Any) -> dict[str, Any]:
    if source is None:
        return {}
    if not isinstance(source, Mapping):
        raise ValidationError("source must be an object")
    allowed = {"provider", "repository", "commitSha", "pipelineRunId", "version"}
    errors: list[dict[str, str]] = []
    unknown = sorted(set(source) - allowed)
    for key in unknown:
        errors.append({"path": f"source.{key}", "message": "unknown field is not allowed"})
    result: dict[str, Any] = {}
    for key in ("provider", "repository", "pipelineRunId", "version"):
        if key in source:
            value = source[key]
            if not isinstance(value, str) or not value.strip() or len(value) > 300:
                errors.append({"path": f"source.{key}", "message": f"{key} must be a short string"})
            else:
                result[key] = value.strip()
    if "commitSha" in source:
        value = source["commitSha"]
        if not isinstance(value, str) or not COMMIT_RE.fullmatch(value.strip().lower()):
            errors.append(
                {
                    "path": "source.commitSha",
                    "message": "commitSha must be a 40-character lowercase hex SHA",
                }
            )
        else:
            result["commitSha"] = value.strip().lower()
    if errors:
        raise ValidationError("invalid deployment source provenance", details=errors)
    return result


def _validate_deployment_payload(payload: Any, environment: str) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise ValidationError("request body must be an object")
    allowed = {
        "projectId",
        "workspaceId",
        "action",
        "desiredState",
        "versionRef",
        "source",
        "idempotencyKey",
        "planHash",
    }
    errors: list[dict[str, str]] = []
    for key in sorted(set(payload) - allowed):
        errors.append({"path": str(key), "message": "unknown field is not allowed"})
    project_id = payload.get("projectId")
    if not isinstance(project_id, str) or not project_id.strip() or len(project_id) > 128:
        errors.append({"path": "projectId", "message": "projectId is required"})
    action = payload.get("action")
    if action not in ACTIONS:
        errors.append({"path": "action", "message": "action must be plan, apply or rollback"})
    if environment not in ENVIRONMENTS:
        errors.append({"path": "environment", "message": "unknown environment"})
    workspace_id = payload.get("workspaceId")
    if workspace_id is not None and (
        not isinstance(workspace_id, str) or not workspace_id.strip() or len(workspace_id) > 128
    ):
        errors.append({"path": "workspaceId", "message": "workspaceId must be a string"})
    desired_state = payload.get("desiredState")
    if desired_state is not None and not isinstance(desired_state, Mapping):
        errors.append({"path": "desiredState", "message": "desiredState must be an object"})
    version_ref = payload.get("versionRef")
    if version_ref is not None and (
        not isinstance(version_ref, str) or "@" not in version_ref or len(version_ref) > 200
    ):
        errors.append({"path": "versionRef", "message": "versionRef must use projectId@version"})
    if action in ("plan", "apply"):
        if bool(desired_state is not None) == bool(version_ref is not None):
            errors.append(
                {
                    "path": "desiredState",
                    "message": "provide exactly one of desiredState or versionRef",
                }
            )
    if action == "rollback":
        if desired_state is not None or version_ref is not None:
            errors.append(
                {
                    "path": "action",
                    "message": "rollback does not accept desiredState or versionRef",
                }
            )
    idempotency_key = payload.get("idempotencyKey")
    if idempotency_key is not None and (
        not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 255
    ):
        errors.append({"path": "idempotencyKey", "message": "idempotencyKey must be a short string"})
    plan_hash = payload.get("planHash")
    if plan_hash is not None and (
        not isinstance(plan_hash, str) or not PLAN_HASH_RE.fullmatch(plan_hash)
    ):
        errors.append({"path": "planHash", "message": "planHash must be a 64-character hex digest"})
    if errors:
        raise ValidationError("invalid deployment request", details=errors)
    return {
        "projectId": project_id.strip(),
        "workspaceId": workspace_id.strip() if isinstance(workspace_id, str) else None,
        "action": action,
        "desiredState": desired_state,
        "versionRef": version_ref,
        "source": _validate_source(payload.get("source")),
        "idempotencyKey": idempotency_key.strip() if isinstance(idempotency_key, str) else None,
        "planHash": plan_hash,
    }


def _validate_version_payload(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise ValidationError("request body must be an object")
    allowed = {"desiredState", "metadata"}
    errors: list[dict[str, str]] = []
    for key in sorted(set(payload) - allowed):
        errors.append({"path": str(key), "message": "unknown field is not allowed"})
    desired = payload.get("desiredState")
    if not isinstance(desired, Mapping) or not desired:
        errors.append({"path": "desiredState", "message": "desiredState is required"})
    metadata = payload.get("metadata")
    if metadata is not None and not isinstance(metadata, Mapping):
        errors.append({"path": "metadata", "message": "metadata must be an object"})
    if errors:
        raise ValidationError("invalid project version request", details=errors)
    return {"desiredState": desired, "metadata": metadata or {}}


def create_app(
    *,
    store: Any | None = None,
    router: EnvironmentRouter | None = None,
    engine: PlatformDeploymentEngine | None = None,
    verify_token_fn: Any | None = None,
    scope_authorizer: ScopeAuthorizer | None = None,
    userinfo_url: str | None = None,
    issuer: str | None = None,
) -> FastAPI:
    selected_router = router or EnvironmentRouter(
        secret_resolver=HttpSecretBrokerResolver.from_env()
    )
    if store is None:
        database_url = os.environ.get("DEPLOYMENT_DATABASE_URL", "").strip()
        if database_url:
            pg_store = PostgresDeploymentStore(database_url)
            pg_store.ensure_schema()
            store = pg_store
        else:
            store = MemoryDeploymentStore()
    authorizer = scope_authorizer or ScopeAuthorizer(
        selected_router.config.get("scopes") or []
    )
    selected_engine = engine or PlatformDeploymentEngine(store, selected_router)
    verifier = verify_token_fn or verify_token
    resolved_userinfo = userinfo_url or os.environ.get(
        "DEX_USERINFO_URL", "http://dex:5556/userinfo"
    )
    resolved_issuer = issuer or os.environ.get("DEX_ISSUER", "http://dex:5556")

    app = FastAPI(
        title="Alembic Platform Deployment API",
        version="1.0.0",
        description="Environment-aware deployment API hosting the shared deployment engine.",
    )
    app.state.store = store
    app.state.router = selected_router
    app.state.engine = selected_engine
    app.state.scope_authorizer = authorizer
    try:
        install_fastapi(app, SERVICE_NAME, ARCH_ID)
    except Exception:  # noqa: BLE001 - telemetry is fail-open
        pass

    def authenticate(
        authorization: str | None = Header(default=None, alias="Authorization"),
    ) -> dict[str, Any]:
        if not authorization or not authorization.startswith("Bearer "):
            raise AuthError(401, "missing bearer token")
        token = authorization.split(" ", 1)[1].strip()
        if not token:
            raise AuthError(401, "missing bearer token")
        return verifier(
            token, userinfo_url=resolved_userinfo, issuer=resolved_issuer
        )

    @app.exception_handler(AuthError)
    async def auth_error_handler(request: Request, exc: AuthError) -> JSONResponse:
        code = "unauthorized" if exc.status_code == 401 else "forbidden"
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else {}
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": code, "message": exc.detail}},
            headers=headers,
        )

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        return _error(exc.status_code, exc.code, exc.detail, exc.details)

    @app.exception_handler(EnvironmentConfigError)
    async def environment_config_error_handler(
        request: Request, exc: EnvironmentConfigError
    ) -> JSONResponse:
        return _error(503, "deployment_configuration_error", str(exc))

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": SERVICE_NAME,
            "version": "1.0.0",
            "openapiVersion": "1.0.0",
        }

    @app.put("/api/v1/projects/{projectId}/versions/{version}")
    def store_project_version(
        projectId: str,
        version: str,
        payload: Any = Body(...),
        claims: dict[str, Any] = Depends(authenticate),
    ) -> JSONResponse:
        authorizer.require_project(
            claims, project_id=projectId, action="version.write"
        )
        if not VERSION_RE.fullmatch(version):
            raise ValidationError("invalid project version identifier")
        body = _validate_version_payload(payload)
        record, created = selected_engine.store_version(
            project_id=projectId,
            version=version,
            desired_state=body["desiredState"],
            metadata=body["metadata"],
            actor=str(claims.get("sub") or ""),
        )
        return JSONResponse(
            status_code=201 if created else 200, content=record
        )

    @app.get("/api/v1/projects/{projectId}/versions/{version}")
    def get_project_version(
        projectId: str,
        version: str,
        claims: dict[str, Any] = Depends(authenticate),
    ) -> dict[str, Any]:
        authorizer.require_project(claims, project_id=projectId, action="read")
        record = selected_engine.get_version(projectId, version)
        if record is None:
            raise NotFoundError(f"project version {projectId}@{version} not found")
        return record

    @app.post("/api/v1/environments/{environment}/deployments")
    def request_deployment(
        environment: str,
        payload: Any = Body(...),
        claims: dict[str, Any] = Depends(authenticate),
    ) -> JSONResponse:
        body = _validate_deployment_payload(payload, environment)
        authorizer.require(
            claims,
            project_id=body["projectId"],
            environment=environment,
            action=body["action"],
        )
        record, replayed = selected_engine.deploy(
            action=body["action"],
            project_id=body["projectId"],
            environment=environment,
            workspace_id=body["workspaceId"],
            desired_state=body["desiredState"],
            version_ref=body["versionRef"],
            source=body["source"],
            idempotency_key=body["idempotencyKey"],
            plan_hash=body["planHash"],
            actor=str(claims.get("sub") or ""),
        )
        response = {**record, "replayed": replayed}
        return JSONResponse(
            status_code=200 if replayed else 201, content=response
        )

    @app.get("/api/v1/environments/{environment}/deployments/{deploymentId}")
    def get_deployment(
        environment: str,
        deploymentId: str,
        claims: dict[str, Any] = Depends(authenticate),
    ) -> dict[str, Any]:
        if environment not in ENVIRONMENTS:
            raise ValidationError("unknown environment")
        record = store.get_deployment(deploymentId)
        if record is None or record.get("environment") != environment:
            raise NotFoundError(f"deployment {deploymentId!r} not found")
        authorizer.require(
            claims,
            project_id=str(record["projectId"]),
            environment=environment,
            action="read",
        )
        return record

    return app


app = create_app()
