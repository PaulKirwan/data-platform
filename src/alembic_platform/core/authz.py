"""Dex OIDC bearer-token authentication and role mapping for control APIs.

The reference stack uses Dex client-credentials service tokens (phase 1 of
DEC-DP-014).  Control-plane endpoints validate a bearer token through Dex's
userinfo endpoint, verify issuer and expiry, then map the token's audience or
OIDC groups to a platform role:

* ``operator`` — may trigger orchestrator jobs, ontology rebuilds and chaos
  drills; defaults to the ``svc-platform`` service identity and the
  ``platform-operators`` group;
* ``viewer`` — may inspect control-plane status; defaults to ``svc-serving``
  and ``svc-agents`` and the ``platform-viewers`` group.

The allow-lists are environment-driven so a future human-login connector (or a
dedicated control client) can be added without changing the services.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Iterable, Mapping


class AuthError(Exception):
    """Authentication/authorization failure with an HTTP-style status."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass(frozen=True)
class Principal:
    subject: str
    audience: str
    role: str
    token: str
    claims: Mapping[str, Any]


def _csv_env(name: str, default: str) -> set[str]:
    return {
        item.strip()
        for item in os.environ.get(name, default).split(",")
        if item.strip()
    }


def _as_set(value: Iterable[str] | None) -> set[str] | None:
    return {str(item).strip() for item in value if str(item).strip()} if value is not None else None


def _token_audiences(claims: Mapping[str, Any]) -> set[str]:
    aud = claims.get("aud", "")
    audiences = {str(item) for item in aud} if isinstance(aud, (list, tuple)) else {str(aud)}
    for key in ("client_id", "azp"):
        value = claims.get(key)
        if value:
            audiences.add(str(value))
    audiences.discard("")
    return audiences


def _token_groups(claims: Mapping[str, Any]) -> set[str]:
    groups = claims.get("groups") or []
    if isinstance(groups, str):
        groups = [groups]
    return {str(item) for item in groups}


def role_for_claims(
    claims: Mapping[str, Any],
    *,
    operator_clients: Iterable[str] | None = None,
    viewer_clients: Iterable[str] | None = None,
    operator_groups: Iterable[str] | None = None,
    viewer_groups: Iterable[str] | None = None,
) -> str | None:
    """Map verified token claims to ``operator``, ``viewer`` or ``None``."""
    op_clients = _as_set(operator_clients) if operator_clients is not None else _csv_env(
        "CONTROL_OPERATOR_CLIENTS", "svc-platform"
    )
    ro_clients = _as_set(viewer_clients) if viewer_clients is not None else _csv_env(
        "CONTROL_VIEWER_CLIENTS", "svc-serving,svc-agents"
    )
    op_groups = _as_set(operator_groups) if operator_groups is not None else _csv_env(
        "CONTROL_OPERATOR_GROUPS", "platform-operators"
    )
    ro_groups = _as_set(viewer_groups) if viewer_groups is not None else _csv_env(
        "CONTROL_VIEWER_GROUPS", "platform-viewers"
    )
    audiences = _token_audiences(claims)
    groups = _token_groups(claims)
    if audiences & op_clients or groups & op_groups:
        return "operator"
    if audiences & ro_clients or groups & ro_groups:
        return "viewer"
    return None


def verify_token(
    token: str,
    *,
    userinfo_url: str | None = None,
    issuer: str | None = None,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Validate a bearer token at Dex's userinfo endpoint and check claims."""
    if not token:
        raise AuthError(401, "missing bearer token")
    url = userinfo_url or os.environ.get(
        "DEX_USERINFO_URL", "http://dex:5556/userinfo"
    )
    request = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            claims = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise AuthError(401, "invalid or expired bearer token") from exc
        raise AuthError(503, f"identity provider returned HTTP {exc.code}") from exc
    except (urllib.error.URLError, OSError, ValueError, json.JSONDecodeError) as exc:
        raise AuthError(503, "identity provider unavailable") from exc
    if not isinstance(claims, dict) or not claims.get("sub"):
        raise AuthError(401, "token userinfo response is incomplete")

    expected_issuer = issuer or os.environ.get("DEX_ISSUER", "http://dex:5556")
    if expected_issuer and claims.get("iss") != expected_issuer:
        raise AuthError(401, "token issuer mismatch")
    expires = claims.get("exp")
    if not isinstance(expires, (int, float)) or expires <= time.time() - 30:
        raise AuthError(401, "token is expired or has no expiry")
    return claims


def authenticate_header(
    authorization: str | None,
    *,
    userinfo_url: str | None = None,
    issuer: str | None = None,
    timeout: float = 5.0,
) -> Principal:
    """Authenticate an ``Authorization: Bearer ...`` header to a Principal."""
    if not authorization or not authorization.startswith("Bearer "):
        raise AuthError(401, "missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise AuthError(401, "missing bearer token")
    claims = verify_token(
        token, userinfo_url=userinfo_url, issuer=issuer, timeout=timeout
    )
    role = role_for_claims(claims)
    if role is None:
        raise AuthError(403, "token has no control-plane role")
    aud = claims.get("aud", "")
    audience = aud if isinstance(aud, str) else ",".join(str(x) for x in aud)
    return Principal(
        subject=str(claims.get("sub", "")),
        audience=audience,
        role=role,
        token=token,
        claims=claims,
    )


def require_role(principal: Principal, role: str) -> None:
    """Require the operator role for mutating control-plane actions."""
    if role == "operator" and principal.role != "operator":
        raise AuthError(403, "operator role required")
    if role == "viewer" and principal.role not in ("viewer", "operator"):
        raise AuthError(403, "viewer role required")
