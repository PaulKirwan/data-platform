# @arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API
"""Dex client-credentials token provider for environment deployment principals.

# ArchID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API"
"""
from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass
from typing import Any, Mapping

import httpx

from .engine.errors import ServiceUnavailableError


@dataclass(frozen=True)
class IssuedToken:
    token: str
    subject: str


class DexClientTokenProvider:
    def __init__(
        self,
        *,
        token_url: str = "http://dex:5556/token",
        transport: httpx.BaseTransport | None = None,
        timeout: float = 10.0,
    ) -> None:
        self.token_url = token_url
        self.transport = transport
        self.timeout = timeout
        self._cache: dict[str, tuple[IssuedToken, float]] = {}

    @staticmethod
    def _subject(token: str, fallback: str) -> str:
        try:
            payload = token.split(".")[1]
            payload += "=" * (-len(payload) % 4)
            claims = json.loads(base64.urlsafe_b64decode(payload))
            subject = claims.get("sub")
            if isinstance(subject, str) and subject:
                return subject
        except Exception:  # noqa: BLE001 - fallback to client id
            pass
        return fallback

    def __call__(self, resolved_env: Mapping[str, Any]) -> IssuedToken:
        credentials = resolved_env.get("credentials") or {}
        client_id = str(credentials.get("clientId") or "")
        client_secret = str(credentials.get("clientSecret") or "")
        if not client_id or not client_secret:
            raise ServiceUnavailableError(
                "deployment principal credentials are unavailable",
                code="token_unavailable",
            )
        cached = self._cache.get(client_id)
        if cached is not None and time.monotonic() < cached[1] - 10:
            return cached[0]
        try:
            with httpx.Client(
                transport=self.transport, timeout=self.timeout
            ) as client:
                response = client.post(
                    self.token_url,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "scope": "openid",
                    },
                    headers={"Accept": "application/json"},
                )
            if response.status_code >= 400:
                raise ServiceUnavailableError(
                    "deployment principal authentication failed",
                    code="token_unavailable",
                )
            payload = response.json()
        except ServiceUnavailableError:
            raise
        except (httpx.HTTPError, ValueError) as exc:
            raise ServiceUnavailableError(
                "identity provider unavailable for deployment principal",
                code="token_unavailable",
            ) from exc
        token = payload.get("access_token") if isinstance(payload, Mapping) else None
        if not isinstance(token, str) or not token:
            raise ServiceUnavailableError(
                "deployment principal token response is incomplete",
                code="token_unavailable",
            )
        expires_in = payload.get("expires_in", 300) if isinstance(payload, Mapping) else 300
        issued = IssuedToken(token=token, subject=self._subject(token, client_id))
        self._cache[client_id] = (
            issued,
            time.monotonic()
            + max(30.0, float(expires_in) if isinstance(expires_in, (int, float)) else 300.0),
        )
        return issued
