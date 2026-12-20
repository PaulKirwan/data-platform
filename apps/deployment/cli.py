"""Portable platform deployment CLI for project repositories and pipelines.

# @arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API
# @arch-rel: REL-CICD-DEPLOYMENT-01
# @arch-rel: REL-CONTROL-PLANE-DEPLOYMENT-01

Obtains a short-lived scoped OIDC token (client credentials) and submits the
project contract/config to the platform Deployment API. Supports plan,
plan+apply, apply with an explicit plan hash, and rollback. Never prints tokens
or secrets.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Mapping

import yaml


class CliError(RuntimeError):
    pass


def _request(
    method: str,
    url: str,
    *,
    body: Mapping[str, Any] | None = None,
    form: Mapping[str, str] | None = None,
    token: str | None = None,
    timeout: float = 30.0,
) -> tuple[int, Any]:
    headers = {"Accept": "application/json"}
    data: bytes | None = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    elif form is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        data = urllib.parse.urlencode(form).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            status = response.status
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        status = exc.code
    except (urllib.error.URLError, OSError) as exc:
        raise CliError(f"request failed ({exc.__class__.__name__})") from exc
    if not raw:
        return status, None
    try:
        return status, json.loads(raw.decode("utf-8"))
    except ValueError:
        return status, raw.decode("utf-8", errors="replace")


def _token_from_env() -> str:
    token = os.environ.get("DEPLOYMENT_TOKEN", "").strip()
    if token:
        return token
    token_url = os.environ.get("DEX_TOKEN_URL", "http://dex:5556/token")
    client_id = os.environ.get("DEPLOYMENT_CLIENT_ID", "").strip()
    client_secret = os.environ.get("DEPLOYMENT_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise CliError(
            "DEPLOYMENT_TOKEN or DEPLOYMENT_CLIENT_ID/DEPLOYMENT_CLIENT_SECRET is required"
        )
    status, payload = _request(
        "POST",
        token_url,
        form={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
            "scope": "openid",
        },
    )
    if status != 200 or not isinstance(payload, Mapping) or not payload.get("access_token"):
        raise CliError("identity provider token request failed")
    return str(payload["access_token"])


def _load_desired_state(path: str) -> dict[str, Any]:
    text = Path(path).read_text(encoding="utf-8")
    try:
        if path.lower().endswith(".json"):
            data = json.loads(text)
        else:
            data = yaml.safe_load(text)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise CliError("desired-state file is not valid YAML/JSON") from exc
    if not isinstance(data, dict):
        raise CliError("desired-state file must contain an object")
    return data


def _api(
    api_url: str,
    method: str,
    path: str,
    token: str,
    body: Mapping[str, Any] | None = None,
) -> tuple[int, Any]:
    status, payload = _request(method, api_url.rstrip("/") + path, body=body, token=token)
    if status >= 400:
        code = "request_failed"
        message = f"HTTP {status}"
        if isinstance(payload, Mapping) and isinstance(payload.get("error"), Mapping):
            code = str(payload["error"].get("code") or code)
            message = str(payload["error"].get("message") or message)
        raise CliError(f"deployment API {method} {path} failed: {code}: {message}")
    return status, payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default=os.environ.get("DEPLOYMENT_API_URL", "http://127.0.0.1:8206"))
    parser.add_argument("--config", help="Desired-state project contract/config YAML or JSON")
    parser.add_argument("--project", required=True)
    parser.add_argument("--workspace", default="")
    parser.add_argument("--environment", required=True, choices=["develop", "uat", "production"])
    parser.add_argument("--action", default="apply", choices=["plan", "apply", "rollback"])
    parser.add_argument("--plan-hash", default="")
    parser.add_argument("--provider", default=os.environ.get("CI_FORGE", "forgejo"))
    parser.add_argument("--repository", default=os.environ.get("CI_REPO", ""))
    parser.add_argument("--commit", default=os.environ.get("CI_COMMIT_SHA", ""))
    parser.add_argument("--pipeline-run", default=os.environ.get("CI_PIPELINE_NUMBER", ""))
    parser.add_argument("--idempotency-key", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        token = _token_from_env()
        source: dict[str, Any] = {"provider": args.provider}
        if args.repository:
            source["repository"] = args.repository
        if args.commit:
            source["commitSha"] = args.commit
        if args.pipeline_run:
            source["pipelineRunId"] = str(args.pipeline_run)
        desired: dict[str, Any] | None = None
        if args.action in ("plan", "apply"):
            if not args.config:
                raise CliError("--config is required for plan/apply")
            desired = _load_desired_state(args.config)
        base_key = args.idempotency_key or (
            f"{args.project}-{args.environment}-{args.action}-{(args.commit or 'local')[:12]}"
        )
        path = f"/api/v1/environments/{args.environment}/deployments"
        evidence: dict[str, Any] = {}
        if args.action == "apply":
            plan_hash = args.plan_hash
            if not plan_hash:
                plan_body = {
                    "projectId": args.project,
                    "workspaceId": args.workspace or None,
                    "action": "plan",
                    "desiredState": desired,
                    "source": source,
                    "idempotencyKey": f"{base_key}-plan",
                }
                _status, planned = _api(args.api_url, "POST", path, token, plan_body)
                plan_hash = str(planned["planHash"])
                evidence["planId"] = planned.get("id")
            apply_body = {
                "projectId": args.project,
                "workspaceId": args.workspace or None,
                "action": "apply",
                "desiredState": desired,
                "source": source,
                "planHash": plan_hash,
                "idempotencyKey": f"{base_key}-apply",
            }
            _status, result = _api(args.api_url, "POST", path, token, apply_body)
        elif args.action == "plan":
            plan_body = {
                "projectId": args.project,
                "workspaceId": args.workspace or None,
                "action": "plan",
                "desiredState": desired,
                "source": source,
                "idempotencyKey": f"{base_key}-plan",
            }
            _status, result = _api(args.api_url, "POST", path, token, plan_body)
        else:
            rollback_body = {
                "projectId": args.project,
                "workspaceId": args.workspace or None,
                "action": "rollback",
                "source": source,
                "idempotencyKey": f"{base_key}-rollback",
            }
            _status, result = _api(args.api_url, "POST", path, token, rollback_body)
        summary = {
            "id": result.get("id"),
            "status": result.get("status"),
            "environment": result.get("environment"),
            "planHash": result.get("planHash"),
            "replayed": result.get("replayed", False),
            **evidence,
        }
        if args.json:
            print(json.dumps(summary, sort_keys=True))
        else:
            print(
                "DEPLOYMENT-CLI-OK "
                f"id={summary['id']} status={summary['status']} "
                f"environment={summary['environment']} plan={str(summary['planHash'])[:12]}"
            )
        return 0
    except CliError as exc:
        print(f"DEPLOYMENT-CLI-FAILED {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - never print secrets
        print(
            f"DEPLOYMENT-CLI-FAILED {exc.__class__.__name__}", file=sys.stderr
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
