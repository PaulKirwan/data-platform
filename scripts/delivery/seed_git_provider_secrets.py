#!/usr/bin/env python3
"""Seed control-plane Git provider credential references in OpenBao.

Reads local-only `GIT_FORGEJO_TOKEN` / `GIT_GITEA_TOKEN` environment values and
writes them to OpenBao KV v2 under `control-plane/git/<provider>/token` so the
control-plane KeyVault broker can resolve them for repository bindings and
proposals. Values are never printed, audited or committed. Empty configuration
skips cleanly; write failures retry and fail closed.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Callable, Mapping

SECRET_PATHS: dict[str, str] = {
    "GIT_FORGEJO_TOKEN": "control-plane/git/forgejo/token",
    "GIT_GITEA_TOKEN": "control-plane/git/gitea/token",
}


def seed_git_provider_secrets(
    *,
    base_url: str,
    root_token: str,
    secrets: Mapping[str, str],
    opener: Callable[..., Any] = urllib.request.urlopen,
    attempts: int = 30,
    retry_seconds: float = 1.0,
) -> list[str]:
    base = base_url.rstrip("/")
    if not base:
        raise ValueError("OpenBao URL is required")
    if not root_token:
        raise ValueError("OpenBao token is required")
    configured = [
        (path, secrets.get(variable, "").strip())
        for variable, path in SECRET_PATHS.items()
        if secrets.get(variable, "").strip()
    ]
    seeded: list[str] = []
    for path, value in configured:
        payload = json.dumps({"data": {"value": value}}).encode("utf-8")
        url = f"{base}/v1/secret/data/{path}"
        last_error = ""
        for attempt in range(max(1, attempts)):
            request = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "X-Vault-Token": root_token,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                method="POST",
            )
            try:
                with opener(request, timeout=5) as response:
                    response.read()
                seeded.append(path)
                last_error = ""
                break
            except (urllib.error.URLError, OSError) as exc:
                last_error = exc.__class__.__name__
                if attempt + 1 < max(1, attempts) and retry_seconds > 0:
                    time.sleep(retry_seconds)
        if last_error:
            raise RuntimeError(
                f"OpenBao unavailable while seeding {path} ({last_error})"
            )
    return seeded


def main() -> int:
    values = {
        variable: os.environ.get(variable, "")
        for variable in SECRET_PATHS
    }
    if not any(item.strip() for item in values.values()):
        print(
            "GIT-PROVIDER-SECRETS-SKIPPED no GIT_FORGEJO_TOKEN/GIT_GITEA_TOKEN configured"
        )
        return 0
    try:
        seeded = seed_git_provider_secrets(
            base_url=os.environ.get("OPENBAO_URL", "http://openbao:8200"),
            root_token=os.environ.get("OPENBAO_DEV_ROOT_TOKEN")
            or os.environ.get("OPENBAO_TOKEN", ""),
            secrets=values,
        )
    except Exception as exc:  # noqa: BLE001 - never print configured token values
        print(
            f"GIT-PROVIDER-SECRETS-FAILED {exc.__class__.__name__}: {exc}",
            file=sys.stderr,
        )
        return 1
    print("GIT-PROVIDER-SECRETS-SEEDED " + ",".join(seeded))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
