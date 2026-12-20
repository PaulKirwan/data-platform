"""Control-plane bearer authentication and role-mapping tests."""
from __future__ import annotations

import io
import json
import sys
import time
import urllib.error
from pathlib import Path
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from alembic_platform.core import authz  # noqa: E402


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def _userinfo(claims: dict) -> _Response:
    return _Response(json.dumps(claims).encode())


def test_role_mapping_uses_audience_and_groups() -> None:
    assert authz.role_for_claims({"aud": "svc-platform"}) == "operator"
    assert authz.role_for_claims({"aud": "svc-serving"}) == "viewer"
    assert authz.role_for_claims({"aud": "svc-agents"}) == "viewer"
    assert authz.role_for_claims({"aud": "other"}) is None
    assert authz.role_for_claims({"aud": "other", "groups": ["platform-operators"]}) == "operator"
    assert authz.role_for_claims({"aud": ["x", "svc-platform"]}) == "operator"


def test_authenticate_header_returns_operator_principal() -> None:
    claims = {
        "sub": "opaque-sub",
        "aud": "svc-platform",
        "iss": "http://dex:5556",
        "exp": int(time.time()) + 3600,
    }
    with mock.patch.object(authz.urllib.request, "urlopen", return_value=_userinfo(claims)):
        principal = authz.authenticate_header("Bearer token-value")
    assert principal.role == "operator"
    assert principal.audience == "svc-platform"
    assert principal.token == "token-value"


def test_authenticate_rejects_missing_or_invalid_tokens() -> None:
    with pytest.raises(authz.AuthError) as missing:
        authz.authenticate_header(None)
    assert missing.value.status_code == 401
    with mock.patch.object(
        authz.urllib.request,
        "urlopen",
        side_effect=urllib.error.HTTPError("http://dex", 401, "unauthorized", {}, None),
    ):
        with pytest.raises(authz.AuthError) as invalid:
            authz.authenticate_header("Bearer bad")
    assert invalid.value.status_code == 401


def test_authenticate_rejects_expired_and_wrong_issuer() -> None:
    expired = {
        "sub": "s",
        "aud": "svc-platform",
        "iss": "http://dex:5556",
        "exp": int(time.time()) - 3600,
    }
    with mock.patch.object(authz.urllib.request, "urlopen", return_value=_userinfo(expired)):
        with pytest.raises(authz.AuthError) as exc:
            authz.authenticate_header("Bearer token")
    assert "expired" in exc.value.detail

    wrong_issuer = {
        "sub": "s",
        "aud": "svc-platform",
        "iss": "http://evil:5556",
        "exp": int(time.time()) + 3600,
    }
    with mock.patch.object(authz.urllib.request, "urlopen", return_value=_userinfo(wrong_issuer)):
        with pytest.raises(authz.AuthError) as exc2:
            authz.authenticate_header("Bearer token")
    assert "issuer" in exc2.value.detail


def test_viewer_cannot_perform_operator_action() -> None:
    claims = {
        "sub": "s",
        "aud": "svc-serving",
        "iss": "http://dex:5556",
        "exp": int(time.time()) + 3600,
    }
    with mock.patch.object(authz.urllib.request, "urlopen", return_value=_userinfo(claims)):
        principal = authz.authenticate_header("Bearer token")
    assert principal.role == "viewer"
    authz.require_role(principal, "viewer")
    with pytest.raises(authz.AuthError) as exc:
        authz.require_role(principal, "operator")
    assert exc.value.status_code == 403
