"""Provider-neutral secret manager adapter boundary (OpenBao first backend).

ArchID = "SYS-DATA-PLATFORM.CNT-KEYVAULT.CMP-OPENBAO"
@arch-rel: REL-KEYVAULT-KEYVAULT-01

The broker depends only on the ``SecretProvider`` resolve contract. OpenBao KV
v2 is the first implementation; swapping to another keyvault provider requires
a new adapter selected by configuration, not changes to broker routes or
clients. Provider credentials and secret values never appear in error text.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import PurePosixPath
from typing import Callable, Mapping, Protocol
from urllib.parse import quote


class SecretReferenceError(ValueError):
    """Invalid provider-neutral ``secret://`` reference."""


class SecretNotFoundError(Exception):
    """The provider has no secret at the requested reference."""


class SecretProviderError(Exception):
    """Provider unavailable, misconfigured or returned an invalid response."""


class SecretProvider(Protocol):
    provider_name: str

    def resolve(self, reference: str) -> str: ...


def validate_reference(reference: object) -> str:
    if not isinstance(reference, str) or not reference.startswith("secret://"):
        raise SecretReferenceError("secret reference must start with secret://")
    path = reference[len("secret://"):]
    if (
        not path
        or ".." in path
        or "//" in path
        or path.startswith("/")
        or path.endswith("/")
        or "\\" in path
    ):
        raise SecretReferenceError("secret reference path is not safe")
    candidate = PurePosixPath(path)
    if any(part in ("", ".", "..") for part in candidate.parts):
        raise SecretReferenceError("secret reference path is not safe")
    return reference


def _default_request(
    method: str, url: str, headers: Mapping[str, str], timeout: float
) -> tuple[int, bytes]:
    request = urllib.request.Request(
        url, headers=dict(headers), method=method
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(getattr(response, "status", 200)), response.read()
    except urllib.error.HTTPError as exc:
        return int(exc.code), exc.read()
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        raise SecretProviderError("secret provider unavailable") from exc


class OpenBaoProvider:
    provider_name = "openbao"

    def __init__(
        self,
        *,
        base_url: str,
        mount: str = "secret",
        timeout: float = 5.0,
        token_resolver: Callable[[], str] | None = None,
        token_env: str = "OPENBAO_TOKEN",
        request_fn: Callable[[str, str, Mapping[str, str], float], tuple[int, bytes]] | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.mount = mount.strip("/") or "secret"
        self.timeout = timeout
        self._token_resolver = token_resolver
        self._token_env = token_env
        self._request = request_fn or _default_request

    def _token(self) -> str:
        token = (
            self._token_resolver()
            if self._token_resolver is not None
            else os.environ.get(self._token_env, "")
        )
        if not token:
            raise SecretProviderError(
                "secret provider credentials are not configured"
            )
        return token

    def resolve(self, reference: str) -> str:
        ref = validate_reference(reference)
        path = ref[len("secret://"):]
        token = self._token()
        url = f"{self.base_url}/v1/{self.mount}/data/{quote(path, safe='/')}"
        status, body = self._request(
            "GET",
            url,
            {"X-Vault-Token": token, "Accept": "application/json"},
            self.timeout,
        )
        if status == 404:
            raise SecretNotFoundError("secret reference was not found")
        if status in (401, 403):
            raise SecretProviderError(
                "secret provider rejected broker credentials"
            )
        if status >= 400:
            raise SecretProviderError("secret provider returned an error")
        try:
            payload = json.loads(body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise SecretProviderError(
                "secret provider returned invalid JSON"
            ) from exc
        outer = payload.get("data") if isinstance(payload, Mapping) else None
        inner = outer.get("data") if isinstance(outer, Mapping) else None
        if not isinstance(inner, Mapping):
            raise SecretProviderError(
                "secret provider returned an invalid secret payload"
            )
        value = inner.get("value")
        if isinstance(value, str) and value:
            return value
        strings = [item for item in inner.values() if isinstance(item, str) and item]
        if len(strings) == 1:
            return strings[0]
        raise SecretProviderError(
            "secret provider returned no single secret value"
        )


def provider_from_env() -> SecretProvider:
    backend = os.environ.get("SECRET_MANAGER_PROVIDER", "openbao").strip().lower()
    if backend == "openbao":
        try:
            timeout = float(os.environ.get("OPENBAO_TIMEOUT", "5.0"))
        except ValueError:
            timeout = 5.0
        return OpenBaoProvider(
            base_url=os.environ.get("OPENBAO_URL", "http://openbao:8200"),
            mount=os.environ.get("OPENBAO_KV_MOUNT", "secret"),
            timeout=timeout,
        )
    raise SecretProviderError(
        f"unsupported secret manager provider {backend!r}"
    )
