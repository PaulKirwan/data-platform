"""Model Gateway client (CNT-AGENTS.CMP-LLMCLIENT, DEC-DP-004).

Implements the local-ai-tools Workbench Model Gateway contract: OpenAI-
compatible model listing and chat completions with metadata and
contract-version awareness. The gateway itself is external; when it is not
reachable the client reports that deterministically (no silent fallback to a
different provider).

ArchID = "SYS-DATA-PLATFORM.CNT-AGENTS.CMP-LLMCLIENT"
"""
from __future__ import annotations

import json
import os
import urllib.request

GATEWAY = os.environ.get("MODEL_GATEWAY_URL", "http://model-gateway:8080")
TOKEN = os.environ.get("MODEL_GATEWAY_TOKEN", "")


def _request(path: str, payload: dict | None = None):
    headers = {"Content-Type": "application/json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(payload).encode() if payload else None
    request = urllib.request.Request(
        GATEWAY + path, data=data, headers=headers, method="POST" if data else "GET"
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.load(response)


def models() -> dict:
    return _request("/v1/models")


def complete(prompt: str, model: str = "local/coder") -> dict:
    return _request(
        "/v1/chat/completions",
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        },
    )


def main() -> None:
    try:
        listing = models()
        names = [m["id"] for m in listing.get("data", [])]
        print(f"LLMCLIENT-OK models={names[:3]}")
        reply = complete("Reply with the word: ready")
        content = reply["choices"][0]["message"]["content"].strip()
        print(f"LLMCLIENT-CHAT-OK reply={content[:40]}")
    except Exception as exc:  # noqa: BLE001 - report gateway state honestly
        print(f"LLMCLIENT-UNAVAILABLE {exc}")


if __name__ == "__main__":
    main()
