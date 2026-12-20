# @arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-ENVROUTER
"""Secret broker and Dex token helpers for the Deployment API.

# ArchID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-ENVROUTER"

Credentials are resolved through the platform keyvault broker using a
service-principal token; values are returned only to the engine, never logged,
audited or echoed in errors.
"""
from __future__ import annotations

import os
import time
from typing import Any, Mapping

import httpx

from .engine.errors import ServiceUnavailableError


class HttpSecretBrokerResolver:
    def __init__(
        self,
        *,
        broker_url: str,
        token_url: str,
        client_id: str,
        client_secret: str,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 10.0,
    ) -> None:
        self.broker_url = broker_url.rstrip("/")
        self.token_url = token_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.transport = transport
        self.timeout = timeout
        self._token: str = ""
        self._expires_at: float = 0.0

    @classmethod
    def from_env(cls) -> "HttpSecretBrokerResolver | None":
        broker_url = os.environ.get("SECRET_BROKER_URL", "").strip()
        if not broker_url:
            return None
        return cls(
            broker_url=broker_url,
            token_url=os.environ.get("DEX_TOKEN_URL", "http://dex:5556/token"),
            client_id=os.environ.get("DEX_CLIENT_ID", "svc-platform"),
            client_secret=os.environ.get("DEX_CLIENT_SECRET", ""),
        )

    def _access_token(self) -> str:
        if self._token and time.monotonic() < self._expires_at - 10:
            return self._token
        if not self.client_secret:
            raise ServiceUnavailableError(
                "deployment secret resolver credentials are not configured",
                code="secret_unavailable",
            )
        try:
            with httpx.Client(
                transport=self.transport, timeout=self.timeout
            ) as client:
                response = client.post(
                    self.token_url,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "scope": "openid",
                    },
                    headers={"Accept": "application/json"},
                )
            if response.status_code >= 400:
                raise ServiceUnavailableError(
                    "deployment secret resolver authentication failed",
                    code="secret_unavailable",
                )
            payload = response.json()
            token = payload.get("access_token") if isinstance(payload, Mapping) else None
            if not isinstance(token, str) or not token:
                raise ServiceUnavailableError(
                    "deployment secret resolver returned no token",
                    code="secret_unavailable",
                )
            expires_in = payload.get("expires_in", 300) if isinstance(payload, Mapping) else 300
            self._token = token
            self._expires_at = time.monotonic() + max(
                30.0, float(expires_in) if isinstance(expires_in, (int, float)) else 300.0
            )
            return token
        except ServiceUnavailableError:
            raise
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            raise ServiceUnavailableError(
                "deployment secret resolver unavailable",
                code="secret_unavailable",
            ) from exc

    def resolve(self, reference: str) -> str:
        token = self._access_token()
        try:
            with httpx.Client(
                transport=self.transport, timeout=self.timeout
            ) as client:
                response = client.post(
                    f"{self.broker_url}/v1/secrets/resolve",
                    json={"reference": reference},
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Accept": "application/json",
                    },
                )
        except httpx.HTTPError as exc:
            raise ServiceUnavailableError(
                "deployment secret broker unavailable",
                code="secret_unavailable",
            ) from exc
        if response.status_code >= 400:
            raise ServiceUnavailableError(
                "deployment secret resolution failed",
                code="secret_unavailable",
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise ServiceUnavailableError(
                "deployment secret broker returned invalid JSON",
                code="secret_unavailable",
            ) from exc
        value = payload.get("value") if isinstance(payload, Mapping) else None
        if not isinstance(value, str) or not value:
            raise ServiceUnavailableError(
                "deployment secret resolution returned no value",
                code="secret_unavailable",
            )
        return value
