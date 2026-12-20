"""Unity Catalog service-token helper.

@arch-rel: REL-UC-IDP-01


Exchanges a Dex client-credentials token for a UC-issued token and caches it.
Clients that run inside the compose network can use a pre-written token file
(``/tokens/<service>.token``) so they never need the Dex client secret.

Environment:
  DEX_URL          default http://dex:5556
  UC_AUTH_URL      default http://unitycatalog:8080/api/1.0/unity-control/auth/tokens
  UC_CLIENT_ID     default svc-platform
  UC_CLIENT_SECRET Dex client secret (or the service-specific DEX_* variable)
  UC_TOKEN_FILE    optional token-file path
  UC_TOKEN         optional static UC token (wins over the file)
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

DEX_URL = os.environ.get("DEX_URL", "http://dex:5556").rstrip("/")
UC_AUTH_URL = os.environ.get(
    "UC_AUTH_URL",
    "http://unitycatalog:8080/api/1.0/unity-control/auth/tokens",
)
_CACHE: dict[str, tuple[str, float]] = {}


def _post_form(url: str, fields: dict[str, str]) -> dict:
    request = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(fields).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def _claims(token: str) -> dict:
    payload = token.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    return json.loads(base64.urlsafe_b64decode(payload))


def _token_expiry(token: str) -> float:
    try:
        return float(_claims(token).get("exp", 0))
    except Exception:  # noqa: BLE001 - treat opaque tokens as short-lived
        return 0.0


def _read_file(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    try:
        token = Path(path).read_text().strip()
    except OSError:
        return None
    if token and _token_expiry(token) > time.time() + 60:
        return token
    return None


def _secret_for(client_id: str) -> str:
    explicit = os.environ.get("UC_CLIENT_SECRET")
    if explicit:
        return explicit
    mapping = {
        "svc-platform": "DEX_PLATFORM_CLIENT_SECRET",
        "svc-serving": "DEX_SERVING_CLIENT_SECRET",
        "svc-agents": "DEX_AGENTS_CLIENT_SECRET",
    }
    return os.environ.get(mapping.get(client_id, ""), "")


def get_uc_token(
    client_id: Optional[str] = None,
    secret: Optional[str] = None,
    token_file: Optional[str] = None,
) -> str:
    static = os.environ.get("UC_TOKEN")
    if static:
        return static

    client_id = client_id or os.environ.get("UC_CLIENT_ID", "svc-platform")
    if token_file is None:
        token_file = os.environ.get("UC_TOKEN_FILE")
        if not token_file and os.path.exists("/tokens/platform.token"):
            token_file = "/tokens/platform.token"
    cached = _read_file(token_file)
    if cached:
        return cached

    now = time.time()
    if client_id in _CACHE and _CACHE[client_id][1] > now + 60:
        return _CACHE[client_id][0]

    secret = secret or _secret_for(client_id)
    if not secret:
        raise RuntimeError(
            f"no Dex client secret for {client_id}; set UC_CLIENT_SECRET "
            f"or the matching DEX_*_CLIENT_SECRET"
        )

    dex = _post_form(
        f"{DEX_URL}/token",
        {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": secret,
            "scope": "openid",
        },
    )
    exchanged = _post_form(
        UC_AUTH_URL,
        {
            "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
            "subject_token": dex["access_token"],
            "subject_token_type": "urn:ietf:params:oauth:token-type:jwt",
            "requested_token_type": "urn:ietf:params:oauth:token-type:access_token",
        },
    )
    token = exchanged["access_token"]
    expiry = _token_expiry(token) or now + 3600
    _CACHE[client_id] = (token, expiry)
    return token


def uc_token(client_id: Optional[str] = None,
             secret: Optional[str] = None,
             token_file: Optional[str] = None) -> str:
    return get_uc_token(client_id=client_id, secret=secret, token_file=token_file)


def uc_headers(client_id: Optional[str] = None) -> dict[str, str]:
    return {"Authorization": f"Bearer {get_uc_token(client_id)}"}


def write_token(path: str, client_id: str, secret: str,
                force: bool = False) -> None:
    """Write a UC token, keeping an existing unexpired token.

    Re-running ``docker compose up`` must not rotate every service token:
    long-running clients (Kyuubi, Flink, Trino) cache the file at startup.
    Use ``--force`` for an explicit rotation.
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = _read_file(str(target))
    if existing and not force:
        target.write_text(existing + "\n")
        target.chmod(0o644)
        print(f"TOKEN-KEEP client={client_id} file={path} bytes={len(existing)}")
        return
    token = get_uc_token(client_id=client_id, secret=secret, token_file="")
    target.write_text(token + "\n")
    target.chmod(0o644)
    print(f"TOKEN-OK client={client_id} file={path} bytes={len(token)}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", help="write a UC token to this path")
    parser.add_argument("--force", action="store_true",
                        help="rotate an existing unexpired token")
    parser.add_argument("--client", default=os.environ.get("UC_CLIENT_ID", "svc-platform"))
    parser.add_argument("--secret", default=None)
    args = parser.parse_args()
    if args.write:
        write_token(args.write, args.client,
                    args.secret or _secret_for(args.client), force=args.force)
    else:
        print(get_uc_token(client_id=args.client, secret=args.secret))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
