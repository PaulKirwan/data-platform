#!/usr/bin/env python3
"""Seed platform Deployment API environment credential references in OpenBao.

Uses only standard-library HTTP; values are written to OpenBao KV v2 and never
printed. Local reference placeholders only.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

ENVIRONMENTS = ("develop", "uat", "production")


def main() -> int:
    base_url = os.environ.get("OPENBAO_URL", "http://openbao:8200").rstrip("/")
    token = os.environ.get("OPENBAO_DEV_ROOT_TOKEN") or os.environ.get("OPENBAO_TOKEN", "")
    if not token:
        print("DEPLOYMENT-SECRETS-FAILED missing OpenBao token", file=sys.stderr)
        return 2
    for environment in ENVIRONMENTS:
        client_id = os.environ.get(
            f"DEPLOYMENT_{environment.upper()}_CLIENT_ID", "product-orders-deploy"
        )
        client_secret = os.environ.get(
            f"DEPLOYMENT_{environment.upper()}_CLIENT_SECRET", ""
        )
        if not client_secret:
            print(
                f"DEPLOYMENT-SECRETS-FAILED missing secret for {environment}",
                file=sys.stderr,
            )
            return 2
        payload = json.dumps(
            {"data": {"value": json.dumps({"clientId": client_id, "clientSecret": client_secret})}}
        ).encode("utf-8")
        url = f"{base_url}/v1/secret/data/platform/deployment/{environment}/credentials"
        request = urllib.request.Request(
            url,
            data=payload,
            headers={
                "X-Vault-Token": token,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        last_error = ""
        for attempt in range(30):
            try:
                with urllib.request.urlopen(request, timeout=5) as response:
                    response.read()
                break
            except (urllib.error.URLError, OSError) as exc:
                last_error = exc.__class__.__name__
                time.sleep(1)
        else:
            print(
                f"DEPLOYMENT-SECRETS-FAILED openbao unavailable ({last_error})",
                file=sys.stderr,
            )
            return 1
    print("DEPLOYMENT-SECRETS-SEEDED environments=develop,uat,production")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
