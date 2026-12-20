"""Provider-neutral KeyVault broker API/sidecar.

ArchID = "SYS-DATA-PLATFORM.CNT-KEYVAULT"
ArchID = "SYS-DATA-PLATFORM.CNT-KEYVAULT.CMP-BROKER"
@arch-rel: REL-KEYVAULT-KEYVAULT-01
@arch-rel: REL-KEYVAULT-IDP-01
@arch-rel: REL-CONTROL-PLANE-KEYVAULT-01

Endpoints:
  GET  /health                 public liveness/provider name (no credentials)
  POST /v1/secrets/resolve     authenticate OIDC caller, enforce allowlists and
                               path prefixes, resolve secret:// reference via
                               the provider adapter, return {"value": ...}

No provider-specific SDK is imported here; OpenBao is selected behind the
provider interface (DEC-DP-030) so the keyvault backend can be swapped. Values,
broker tokens and provider tokens are never logged or emitted as telemetry.
"""
from __future__ import annotations

import os
from typing import Any, Iterable, Mapping

from fastapi import Body, Depends, FastAPI, Header, Request, Response
from fastapi.responses import JSONResponse

from alembic_platform.core.authz import AuthError, verify_token
from alembic_platform.governance.keyvault_broker.provider import (
    SecretNotFoundError,
    SecretProvider,
    SecretProviderError,
    SecretReferenceError,
    provider_from_env,
    validate_reference,
)
from alembic_platform.core.telemetry import emit_audit, emit_metric, install_fastapi

SERVICE_NAME = "keyvault-broker"
ARCH_ID = "SYS-DATA-PLATFORM.CNT-KEYVAULT.CMP-BROKER"


def _items(value: Iterable[str] | None, env_name: str, default: str) -> set[str]:
    if value is not None:
        return {str(item).strip() for item in value if str(item).strip()}
    configured = os.environ.get(env_name, default)
    return {item.strip() for item in configured.split(",") if item.strip()}


def _prefixes(value: Iterable[str] | None) -> tuple[str, ...]:
    raw = (
        value
        if value is not None
        else os.environ.get("KEYVAULT_ALLOWED_PREFIXES", "control-plane/").split(",")
    )
    normalized: list[str] = []
    for item in raw:
        text = str(item).strip().strip("/")
        if text:
            normalized.append(text + "/")
    return tuple(normalized)


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message}},
    )


def create_app(
    *,
    provider: SecretProvider | None = None,
    verify_token_fn: Any | None = None,
    allowed_clients: Iterable[str] | None = None,
    allowed_groups: Iterable[str] | None = None,
    allowed_prefixes: Iterable[str] | None = None,
    userinfo_url: str | None = None,
    issuer: str | None = None,
) -> FastAPI:
    selected_provider = provider or provider_from_env()
    verify = verify_token_fn or verify_token
    clients = _items(
        allowed_clients,
        "KEYVAULT_ALLOWED_CLIENTS",
        "svc-control-plane,svc-platform",
    )
    groups = _items(
        allowed_groups,
        "KEYVAULT_ALLOWED_GROUPS",
        "control-plane-deployers,platform-admins",
    )
    prefixes = _prefixes(allowed_prefixes)

    app = FastAPI(title="KeyVault Broker API")
    app.state.provider = selected_provider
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
        claims = verify(token, userinfo_url=userinfo_url, issuer=issuer)
        if not isinstance(claims, Mapping) or not claims.get("sub"):
            raise AuthError(401, "token userinfo response is incomplete")
        raw_aud = claims.get("aud", "")
        audiences = (
            {str(item) for item in raw_aud}
            if isinstance(raw_aud, (list, tuple, set))
            else {str(raw_aud)}
        )
        for key in ("client_id", "azp"):
            if claims.get(key):
                audiences.add(str(claims[key]))
        audiences.discard("")
        raw_groups = claims.get("groups") or []
        principal_groups = (
            {str(item) for item in raw_groups}
            if isinstance(raw_groups, (list, tuple, set))
            else {item.strip() for item in str(raw_groups).split(",") if item.strip()}
        )
        if not (audiences & clients or principal_groups & groups):
            raise AuthError(403, "token is not authorized for keyvault broker")
        return {
            "subject": str(claims["sub"]),
            "audiences": sorted(audiences),
            "groups": sorted(principal_groups),
        }

    @app.exception_handler(AuthError)
    async def auth_error_handler(request: Request, exc: AuthError) -> JSONResponse:
        code = "unauthorized" if exc.status_code == 401 else "forbidden"
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else {}
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": code, "message": exc.detail}},
            headers=headers,
        )

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": SERVICE_NAME,
            "provider": getattr(selected_provider, "provider_name", "unknown"),
        }

    @app.post("/v1/secrets/resolve")
    def resolve_secret(
        response: Response,
        payload: Any = Body(...),
        caller: dict[str, Any] = Depends(authenticate),
    ) -> Any:
        if not isinstance(payload, Mapping):
            return _error(422, "validation_error", "request body must be an object")
        unknown = sorted(set(payload) - {"reference"})
        if unknown:
            return _error(
                422,
                "validation_error",
                f"unknown field(s): {', '.join(str(item) for item in unknown)}",
            )
        reference = payload.get("reference")
        try:
            ref = validate_reference(reference)
        except SecretReferenceError as exc:
            return _error(422, "validation_error", str(exc))
        path = ref[len("secret://"):]
        if not prefixes or not any(path.startswith(prefix) for prefix in prefixes):
            raise AuthError(403, "secret reference is outside the broker caller namespace")
        try:
            value = selected_provider.resolve(ref)
        except SecretNotFoundError:
            return _error(404, "secret_not_found", "secret reference not found")
        except SecretProviderError:
            return _error(503, "secret_unavailable", "secret provider unavailable")
        try:
            emit_audit(
                SERVICE_NAME,
                ARCH_ID,
                "secret.resolved",
                attributes={
                    "secret.reference": ref,
                    "secret.path": path,
                    "actor.subject": caller["subject"],
                },
            )
            emit_metric(
                SERVICE_NAME,
                ARCH_ID,
                "keyvault.resolves",
                1.0,
                unit="1",
                attributes={
                    "actor.subject": caller["subject"],
                    "secret.namespace": path.split("/", 1)[0],
                },
            )
        except Exception:  # noqa: BLE001 - telemetry is fail-open
            pass
        response.headers["Cache-Control"] = "no-store"
        return {"value": value}

    return app


app = create_app()
