"""KeyVault broker/provider tests (provider-neutral boundary + OpenBao adapter)."""
from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from alembic_platform.core.authz import AuthError
from alembic_platform.governance.keyvault_broker.app import create_app as create_broker_app
from alembic_platform.governance.keyvault_broker.provider import (
    OpenBaoProvider,
    SecretNotFoundError,
    SecretProviderError,
    SecretReferenceError,
    provider_from_env,
    validate_reference,
)


class FakeProvider:
    provider_name = "fake"

    def __init__(self) -> None:
        self.values = {"control-plane/git/github/token": "secret-value-123"}
        self.calls: list[str] = []
        self.fail = False

    def resolve(self, reference: str) -> str:
        self.calls.append(reference)
        if self.fail:
            raise SecretProviderError("provider unavailable")
        path = reference[len("secret://"):]
        if path not in self.values:
            raise SecretNotFoundError("missing")
        return self.values[path]


def claims(subject="svc-control-plane", *, aud="svc-control-plane", groups=None):
    return {
        "sub": subject,
        "aud": aud,
        "iss": "http://dex:5556",
        "exp": int(time.time()) + 3600,
        "groups": groups or [],
    }


def make_client(
    provider=None,
    claims_fn=None,
    *,
    allowed_clients=None,
    allowed_groups=None,
    allowed_prefixes=None,
):
    provider = provider or FakeProvider()
    verify = claims_fn or (lambda token, **kwargs: claims())
    app = create_broker_app(
        provider=provider,
        verify_token_fn=verify,
        allowed_clients=allowed_clients or ["svc-control-plane"],
        allowed_groups=allowed_groups or ["control-plane-deployers"],
        allowed_prefixes=allowed_prefixes or ["control-plane/"],
    )
    return TestClient(app), provider


def test_openbao_provider_resolves_kv_v2_and_fails_closed(monkeypatch):
    calls: list[dict] = []

    def fake_request(method, url, headers, timeout):
        calls.append({"method": method, "url": url, "headers": headers})
        return 200, '{"data": {"data": {"value": "bao-secret-value"}}}'.encode()

    provider = OpenBaoProvider(
        base_url="http://openbao:8200",
        mount="secret",
        token_resolver=lambda: "broker-token",
        request_fn=fake_request,
    )
    assert provider.resolve("secret://control-plane/git/github/token") == "bao-secret-value"
    assert calls[0]["method"] == "GET"
    assert calls[0]["url"] == "http://openbao:8200/v1/secret/data/control-plane/git/github/token"
    assert calls[0]["headers"]["X-Vault-Token"] == "broker-token"

    single = OpenBaoProvider(
        base_url="http://openbao:8200",
        token_resolver=lambda: "t",
        request_fn=lambda *a: (200, b'{"data": {"data": {"token": "solo"}}}'),
    )
    assert single.resolve("secret://control-plane/x") == "solo"

    def not_found(*args):
        return 404, b'{"errors": []}'

    with pytest.raises(SecretNotFoundError):
        OpenBaoProvider(
            base_url="http://openbao:8200",
            token_resolver=lambda: "t",
            request_fn=not_found,
        ).resolve("secret://control-plane/missing")

    def failure(*args):
        return 503, b'{"errors": ["down"]}'

    with pytest.raises(SecretProviderError) as exc:
        OpenBaoProvider(
            base_url="http://openbao:8200",
            token_resolver=lambda: "broker-secret-token",
            request_fn=failure,
        ).resolve("secret://control-plane/x")
    assert "broker-secret-token" not in str(exc.value)

    with pytest.raises(SecretProviderError):
        OpenBaoProvider(
            base_url="http://openbao:8200",
            token_resolver=lambda: "",
        ).resolve("secret://control-plane/x")

    for bad in ("plain", "secret://", "secret://../x", "secret://a//b"):
        with pytest.raises(SecretReferenceError):
            validate_reference(bad)

    monkeypatch.setenv("SECRET_MANAGER_PROVIDER", "unsupported")
    with pytest.raises(SecretProviderError):
        provider_from_env()
    monkeypatch.setenv("SECRET_MANAGER_PROVIDER", "openbao")
    monkeypatch.setenv("OPENBAO_URL", "http://openbao.test:8200")
    monkeypatch.setenv("OPENBAO_KV_MOUNT", "kv")
    selected = provider_from_env()
    assert selected.provider_name == "openbao"
    assert selected.base_url == "http://openbao.test:8200"
    assert selected.mount == "kv"


# Test_REL_KEYVAULT_KEYVAULT_01 — broker resolves through provider adapter.
# Test_REL_KEYVAULT_IDP_01 — broker authenticates callers via OIDC claims.
# Test_REL_CONTROL_PLANE_KEYVAULT_01 — control-plane namespace references resolve via broker API.
def test_broker_api_authentication_prefix_scoping_and_audit(monkeypatch):
    captured_audit: list[dict] = []

    def fake_audit(service, arch_id, action, *, attributes=None):
        captured_audit.append(
            {"service": service, "arch_id": arch_id, "action": action, "attributes": attributes or {}}
        )
        return True

    import alembic_platform.governance.keyvault_broker.app as broker_module

    monkeypatch.setattr(broker_module, "emit_audit", fake_audit)
    monkeypatch.setattr(broker_module, "install_fastapi", lambda app, service, arch_id: app)
    client, provider = make_client()

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["provider"] == "fake"

    payload = {"reference": "secret://control-plane/git/github/token"}
    assert client.post("/v1/secrets/resolve", json=payload).status_code == 401

    def invalid_token(token, **kwargs):
        raise AuthError(401, "invalid or expired bearer token")

    bad_client, _ = make_client(claims_fn=invalid_token)
    assert bad_client.post(
        "/v1/secrets/resolve",
        json=payload,
        headers={"Authorization": "Bearer bad"},
    ).status_code == 401

    unauthorized_client, _ = make_client(
        claims_fn=lambda token, **kwargs: claims(aud="svc-other")
    )
    assert unauthorized_client.post(
        "/v1/secrets/resolve",
        json=payload,
        headers={"Authorization": "Bearer token"},
    ).status_code == 403

    allowed = client.post(
        "/v1/secrets/resolve",
        json=payload,
        headers={"Authorization": "Bearer token"},
    )
    assert allowed.status_code == 200
    assert allowed.json() == {"value": "secret-value-123"}
    assert allowed.headers.get("cache-control") == "no-store"
    assert provider.calls == ["secret://control-plane/git/github/token"]
    assert captured_audit and captured_audit[-1]["action"] == "secret.resolved"
    assert captured_audit[-1]["attributes"]["secret.reference"] == payload["reference"]
    assert "secret-value-123" not in repr(captured_audit)

    forbidden_prefix = client.post(
        "/v1/secrets/resolve",
        json={"reference": "secret://platform/admin/token"},
        headers={"Authorization": "Bearer token"},
    )
    assert forbidden_prefix.status_code == 403

    invalid_ref = client.post(
        "/v1/secrets/resolve",
        json={"reference": "not-a-reference"},
        headers={"Authorization": "Bearer token"},
    )
    assert invalid_ref.status_code == 422
    unknown_field = client.post(
        "/v1/secrets/resolve",
        json={"reference": "secret://control-plane/x", "path": "override"},
        headers={"Authorization": "Bearer token"},
    )
    assert unknown_field.status_code == 422
    missing = client.post(
        "/v1/secrets/resolve",
        json={"reference": "secret://control-plane/missing"},
        headers={"Authorization": "Bearer token"},
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "secret_not_found"

    provider.fail = True
    unavailable = client.post(
        "/v1/secrets/resolve",
        json={"reference": "secret://control-plane/git/github/token"},
        headers={"Authorization": "Bearer token"},
    )
    assert unavailable.status_code == 503
    assert unavailable.json()["error"]["code"] == "secret_unavailable"
    assert "secret-value-123" not in unavailable.text
