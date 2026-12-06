"""Model Gateway stub for tests (DEC-DP-004 contract).

Emulates the Workbench Model Gateway's OpenAI-compatible surface so the
platform's client can be verified without the external gateway.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def _json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        if self.path == "/v1/models":
            self._json(
                {
                    "object": "list",
                    "data": [
                        {
                            "id": "local/coder",
                            "object": "model",
                            "owned_by": "workbench",
                            "x_workbench": {"context": 32768, "capabilities": ["text", "tools"]},
                        }
                    ],
                }
            )
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):  # noqa: N802
        if self.path == "/v1/chat/completions":
            self._json(
                {
                    "id": "stub-1",
                    "object": "chat.completion",
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": "ready"},
                        }
                    ],
                }
            )
        else:
            self._json({"error": "not found"}, 404)

    def log_message(self, *args):  # silence
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
