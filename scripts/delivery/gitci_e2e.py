#!/usr/bin/env python3
"""Live Forgejo + Woodpecker local Git/CI testbed verification.

Starts the loopback-only `gitci` profile services, provisions a Forgejo admin
user, OAuth application and separate demo project repository (never a core
system repo), signs in to Woodpecker through the Forgejo OAuth flow, activates
the repository, configures repository secrets, pushes the project contract and
pipeline template, waits for the pipeline to deploy into `develop` through the
Platform Deployment API, verifies the Unity Catalog table and records the run.
No credentials or tokens are printed.
"""
from __future__ import annotations

import base64
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "compose" / "docker-compose.yml"
FORGE_URL = os.environ.get(
    "FORGEJO_PUBLIC_URL", "http://forgejo.localhost:13030"
).rstrip("/")
WP_URL = "http://127.0.0.1:13032"
DEPLOYMENT_URL = "http://127.0.0.1:8206"
UC_URL = "http://127.0.0.1:18080/api/2.1/unity-catalog"
PROJECT = "demo-project"
WORKSPACE = "demo-workspace"
ASSET_SCHEMA = "demo_orders"
ASSET_TABLE = "orders"
RESULT_PATH = ROOT / "build" / "gitci-e2e.json"


def load_env() -> dict[str, str]:
    values: dict[str, str] = {}
    env_path = ROOT / "compose" / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    return values


def compose(*args: str, input_text: str | None = None, check: bool = True):
    command = [
        "docker",
        "compose",
        "-f",
        str(COMPOSE),
        "--profile",
        "gitci",
        "--profile",
        "apps",
        "--profile",
        "compute",
        "--profile",
        "keyvault",
        *args,
    ]
    result = subprocess.run(
        command,
        input=input_text,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise RuntimeError(
            f"docker compose {' '.join(args[:3])} failed: {result.stderr.strip()[:500]}"
        )
    return result


def wait_http(url: str, *, timeout: float = 120.0, expected: set[int] = {200}) -> requests.Response:
    deadline = time.monotonic() + timeout
    last: Any = None
    while time.monotonic() < deadline:
        try:
            response = requests.get(url, timeout=3)
            last = response.status_code
            if response.status_code in expected:
                return response
        except requests.RequestException as exc:
            last = type(exc).__name__
        time.sleep(2)
    raise RuntimeError(f"timed out waiting for {url} (last={last})")


def forge_api(session: requests.Session, method: str, path: str, **kwargs):
    response = session.request(method, f"{FORGE_URL}/api/v1{path}", timeout=15, **kwargs)
    if response.status_code >= 400:
        raise RuntimeError(f"Forgejo {method} {path} failed: HTTP {response.status_code}")
    return response


def wp_api(session: requests.Session, method: str, path: str, token: str = "", **kwargs):
    headers = {**kwargs.pop("headers", {})}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = session.request(
        method, f"{WP_URL}/api{path}", headers=headers, timeout=20, **kwargs
    )
    if response.status_code >= 400:
        raise RuntimeError(
            f"Woodpecker {method} {path} failed: HTTP {response.status_code}: {response.text[:300]}"
        )
    return response


def ensure_admin(env: dict[str, str]) -> tuple[str, str]:
    user = env.get("FORGEJO_ADMIN_USER", "gitci-admin")
    password = env.get("FORGEJO_ADMIN_PASSWORD", "change-me-forgejo-admin")
    email = env.get("FORGEJO_ADMIN_EMAIL", "gitci-admin@data-platform.local")
    result = compose(
        "exec",
        "-T",
        "-u",
        "git",
        "forgejo",
        "/usr/local/bin/forgejo",
        "--work-path",
        "/data/gitea",
        "--config",
        "/data/gitea/conf/app.ini",
        "admin",
        "user",
        "create",
        "--username",
        user,
        "--password",
        password,
        "--email",
        email,
        "--admin",
        "--must-change-password=false",
        check=False,
    )
    if result.returncode != 0:
        # Already exists is acceptable; verify through the API.
        session = requests.Session()
        session.auth = (user, password)
        try:
            forge_api(session, "GET", f"/users/{user}")
            return user, password
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError("failed to provision Forgejo admin user") from exc
    return user, password


def ensure_oauth_app(env: dict[str, str], admin: str, password: str) -> None:
    session = requests.Session()
    session.auth = (admin, password)
    existing = forge_api(session, "GET", "/user/applications/oauth2").json()
    for app in existing if isinstance(existing, list) else []:
        if isinstance(app, dict) and app.get("name") == "woodpecker":
            forge_api(session, "DELETE", f"/user/applications/oauth2/{app['id']}")
    public_wp = env.get(
        "WOODPECKER_PUBLIC_URL", "http://127.0.0.1:13032"
    ).rstrip("/")
    redirect_uris = sorted(
        {
            f"{public_wp}/authorize",
            "http://woodpecker-server:8000/authorize",
        }
    )
    created = forge_api(
        session,
        "POST",
        "/user/applications/oauth2",
        json={
            "name": "woodpecker",
            "redirect_uris": redirect_uris,
            "confidential_client": True,
        },
    ).json()
    client_id = str(created["client_id"])
    client_secret = str(created["client_secret"])
    target = ROOT / ".cache" / "gitci" / "woodpecker.env"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        f"WOODPECKER_FORGEJO_CLIENT={client_id}\n"
        f"WOODPECKER_FORGEJO_SECRET={client_secret}\n"
    )
    target.chmod(0o600)


def persist_woodpecker_token(token: str) -> None:
    """Persist the local Woodpecker API token for read-only Portal discovery."""
    target = ROOT / ".cache" / "gitci" / "woodpecker.env"
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    if target.exists():
        lines = [
            line
            for line in target.read_text().splitlines()
            if not line.startswith("WOODPECKER_TOKEN=")
        ]
    lines.append(f"WOODPECKER_TOKEN={token}")
    target.write_text("\n".join(lines) + "\n")
    target.chmod(0o600)


def project_manifest() -> str:
    asset = {
        "id": "demo-orders-db",
        "name": "Demo Orders Database",
        "kind": "database",
        "description": "Demo project-owned database asset",
        "owner": "gitci-team",
        "classification": "internal",
        "freshnessSla": "24 hours",
        "schemaVersion": "1.0.0",
        "contract": "CONTRACT-DEMO-ORDERS-V1",
        "projectProfile": "deployer",
        "servicePrincipal": "product-orders-deploy",
        "configuration": {
            "catalog": "platform",
            "schema": ASSET_SCHEMA,
            "table": ASSET_TABLE,
        },
        "trust": {"status": "published"},
    }
    return json.dumps(
        {
            "apiVersion": "control-plane.data-platform/v1alpha1",
            "kind": "Project",
            "metadata": {"name": PROJECT, "owner": "gitci-team"},
            "spec": {
                "projectProfile": "deployer",
                "workspaces": [
                    {"name": name, "environment": name, "assets": [asset]}
                    for name in ("develop", "uat", "production")
                ],
            },
        },
        indent=2,
    ) + "\n"


def pipeline_yaml() -> str:
    return """when:
  - event: [push, manual]

steps:
  - name: deploy-platform
    image: data-platform/deployment-api:latest
    environment:
      DEPLOYMENT_API_URL: http://deployment-api:8206
      DEX_TOKEN_URL: http://dex:5556/token
      DEPLOYMENT_CLIENT_ID:
        from_secret: deployment_client_id
      DEPLOYMENT_CLIENT_SECRET:
        from_secret: deployment_client_secret
    commands:
      - |
        set -eu
        ENVIRONMENT=develop
        if [ -n "${CI_COMMIT_TAG:-}" ]; then
          ENVIRONMENT=production
        elif [ "${CI_COMMIT_BRANCH:-main}" = "uat" ]; then
          ENVIRONMENT=uat
        elif [ "${CI_COMMIT_BRANCH:-main}" = "production" ]; then
          ENVIRONMENT=production
        fi
        python -m alembic_platform.deployment.cli \\
          --config project.yaml \\
          --project "$CI_REPO_NAME" \\
          --workspace demo-workspace \\
          --environment "$ENVIRONMENT" \\
          --action apply \\
          --provider forgejo \\
          --repository "$CI_REPO" \\
          --commit "$CI_COMMIT_SHA" \\
          --pipeline-run "$CI_PIPELINE_NUMBER"
"""


def upsert_file(
    session: requests.Session,
    receiver: str,
    repo: str,
    path: str,
    content: str,
    message: str,
) -> str:
    endpoint = f"/repos/{receiver}/{repo}/contents/{path}"
    response = session.get(
        f"{FORGE_URL}/api/v1{endpoint}", params={"ref": "main"}, timeout=15
    )
    body: dict[str, Any] = {
        "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        "message": message,
        "branch": "main",
    }
    if response.status_code == 200:
        existing = response.json()
        existing_content = existing.get("content") or ""
        try:
            decoded = base64.b64decode(existing_content).decode("utf-8")
        except Exception:  # noqa: BLE001
            decoded = ""
        if decoded == content:
            return str(existing.get("sha") or "")
        body["sha"] = existing.get("sha")
        result = forge_api(session, "PUT", endpoint, json=body)
    else:
        result = forge_api(session, "POST", endpoint, json=body)
    payload = result.json()
    commit = payload.get("commit") or payload
    return str(commit.get("sha") or payload.get("content", {}).get("download_url", ""))


def ensure_repo(session: requests.Session, admin: str, env: dict[str, str]) -> int:
    response = session.get(
        f"{FORGE_URL}/api/v1/repos/{admin}/{PROJECT}", timeout=15
    )
    if response.status_code == 404:
        forge_api(
            session,
            "POST",
            "/user/repos",
            json={
                "name": PROJECT,
                "private": False,
                "auto_init": True,
                "default_branch": "main",
            },
        )
        time.sleep(2)
    repo = forge_api(session, "GET", f"/repos/{admin}/{PROJECT}").json()
    stamp = str(int(time.time()))
    upsert_file(
        session,
        admin,
        PROJECT,
        "project.yaml",
        project_manifest(),
        f"Add demo project contract/config {stamp}",
    )
    upsert_file(
        session,
        admin,
        PROJECT,
        ".woodpecker.yaml",
        pipeline_yaml(),
        f"Add demo project pipeline {stamp}",
    )
    # Ensure the Woodpecker-created webhook uses the internal compose service
    # hostname (the Woodpecker UI host is also reachable on loopback).
    hooks = forge_api(session, "GET", f"/repos/{admin}/{PROJECT}/hooks").json()
    for hook in hooks if isinstance(hooks, list) else []:
        config = hook.get("config") or {}
        url = str(config.get("url") or "")
        if "127.0.0.1:13032" in url:
            forge_api(
                session,
                "PATCH",
                f"/repos/{admin}/{PROJECT}/hooks/{hook['id']}",
                json={
                    "config": {
                        "url": url.replace(
                            "http://127.0.0.1:13032",
                            "http://woodpecker-server:8000",
                        ),
                        "content_type": "json",
                    }
                },
            )
    repo = forge_api(session, "GET", f"/repos/{admin}/{PROJECT}").json()
    return int(repo["id"])


def oauth_login_woodpecker(admin: str, password: str) -> str:
    forge = requests.Session()
    wp = requests.Session()
    # Ask Woodpecker where to sign in to Forgejo.
    response = wp.get(f"{WP_URL}/authorize", allow_redirects=False, timeout=15)
    if response.status_code != 303 or "location" not in response.headers:
        raise RuntimeError("Woodpecker OAuth authorize did not redirect")
    auth_url = response.headers["location"].replace(
        "http://forgejo:13030", FORGE_URL
    )
    # Log in on the same external OAuth origin the browser would use so the
    # session cookie is present for the grant form.
    forge.post(
        f"{FORGE_URL}/user/login",
        data={"user_name": admin, "password": password},
        timeout=15,
    )
    response = forge.get(auth_url, allow_redirects=False, timeout=15)
    callback_url = ""
    if response.status_code in (302, 303):
        callback_url = response.headers.get("location", "")
    else:
        html = response.text

        def field(name: str) -> str:
            match = re.search(
                rf'name="{re.escape(name)}"\s+value="([^"]*)"', html
            )
            if not match:
                match = re.search(
                    rf'value="([^"]*)"\s+name="{re.escape(name)}"', html
                )
            return match.group(1) if match else ""

        grant = forge.post(
            f"{FORGE_URL}/login/oauth/grant",
            data={
                "_csrf": field("_csrf"),
                "client_id": field("client_id"),
                "state": field("state"),
                "scope": field("scope"),
                "nonce": field("nonce"),
                "redirect_uri": field("redirect_uri"),
                "granted": "true",
            },
            allow_redirects=False,
            timeout=15,
        )
        callback_url = grant.headers.get("location", "")
    callback_url = callback_url.replace(
        "http://woodpecker-server:8000", WP_URL
    )
    if not callback_url.startswith(f"{WP_URL}/authorize?code="):
        raise RuntimeError("Forgejo OAuth grant did not return a code callback")
    callback = wp.get(callback_url, allow_redirects=False, timeout=15)
    if callback.status_code not in (302, 303):
        raise RuntimeError("Woodpecker OAuth callback failed")
    config = wp.get(f"{WP_URL}/web-config.js", timeout=15).text
    match = re.search(r'WOODPECKER_CSRF\s*=\s*"([^"]*)"', config)
    if not match:
        raise RuntimeError("Woodpecker CSRF value not found")
    token_response = wp.post(
        f"{WP_URL}/api/user/token",
        headers={"X-CSRF-TOKEN": match.group(1)},
        timeout=15,
    )
    if token_response.status_code != 200:
        raise RuntimeError("Woodpecker personal token request failed")
    text = token_response.text.strip()
    try:
        payload = token_response.json()
        if isinstance(payload, dict) and payload.get("token"):
            return str(payload["token"])
    except ValueError:
        pass
    return text.strip('"')


def activate_repo(token: str, repo_remote_id: int, env: dict[str, str]) -> int:
    session = requests.Session()
    response = session.get(
        f"{WP_URL}/api/repos/lookup/{env.get('FORGEJO_ADMIN_USER', 'gitci-admin')}/{PROJECT}",
        headers={"Authorization": f"Bearer {token}"},
        timeout=15,
    )
    repo: dict[str, Any]
    if response.status_code == 200:
        repo = response.json()
    else:
        repo = wp_api(
            session,
            "POST",
            "/repos",
            token=token,
            params={"forge_remote_id": str(repo_remote_id)},
        ).json()
    repo_id = int(repo["id"])
    if not repo.get("active"):
        wp_api(
            session,
            "POST",
            "/repos",
            token=token,
            params={"forge_remote_id": str(repo_remote_id)},
        )
    for name, value in (
        ("deployment_client_id", "woodpecker-demo"),
        (
            "deployment_client_secret",
            env.get(
                "DEX_WOODPECKER_DEMO_CLIENT_SECRET", "change-me-woodpecker-demo"
            ),
        ),
    ):
        session.delete(
            f"{WP_URL}/api/repos/{repo_id}/secrets/{name}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=15,
        )
        wp_api(
            session,
            "POST",
            f"/repos/{repo_id}/secrets",
            token=token,
            json={"name": name, "value": value, "events": ["push", "manual"]},
        )
    return repo_id


def wait_pipeline(
    token: str,
    repo_id: int,
    expected_commit: str,
    *,
    timeout: float = 180.0,
) -> dict[str, Any]:
    session = requests.Session()
    deadline = time.monotonic() + timeout
    last: list[Any] = []
    while time.monotonic() < deadline:
        response = session.get(
            f"{WP_URL}/api/repos/{repo_id}/pipelines",
            headers={"Authorization": f"Bearer {token}"},
            timeout=15,
        )
        if response.status_code == 200:
            pipelines = response.json()
            if isinstance(pipelines, list) and pipelines:
                matching = [
                    item
                    for item in pipelines
                    if str(item.get("commit", "")) == expected_commit
                ]
                last = matching or pipelines
                if matching:
                    latest = sorted(
                        matching, key=lambda item: int(item.get("number", 0))
                    )[-1]
                    status = str(latest.get("status", "")).lower()
                    if status in ("success", "failure", "error", "killed"):
                        return latest
        time.sleep(3)
    raise RuntimeError(f"Woodpecker pipeline timed out; last={last[:1]}")


def uc_table_exists() -> bool:
    admin_token = subprocess.check_output(
        ["docker", "exec", "data-platform-unitycatalog-1", "cat", "etc/conf/token.txt"]
    ).decode().strip()
    response = requests.get(
        f"{UC_URL}/tables/platform.dev_{ASSET_SCHEMA}.{ASSET_TABLE}",
        headers={"Authorization": f"Bearer {admin_token}"},
        timeout=10,
    )
    return response.status_code == 200


def rollback_demo(env: dict[str, str]) -> None:
    token_response = requests.post(
        "http://127.0.0.1:5556/token",
        data={
            "grant_type": "client_credentials",
            "client_id": "woodpecker-demo",
            "client_secret": env.get(
                "DEX_WOODPECKER_DEMO_CLIENT_SECRET", "change-me-woodpecker-demo"
            ),
            "scope": "openid",
        },
        timeout=15,
    )
    if token_response.status_code != 200:
        return
    token = token_response.json()["access_token"]
    requests.post(
        f"{DEPLOYMENT_URL}/api/v1/environments/develop/deployments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "projectId": PROJECT,
            "workspaceId": WORKSPACE,
            "action": "rollback",
            "source": {"provider": "forgejo", "repository": f"gitci-admin/{PROJECT}"},
            "idempotencyKey": f"gitci-cleanup-{int(time.time())}",
        },
        timeout=30,
    )


def main() -> int:
    env = load_env()
    try:
        compose("build", "deployment-api")
        compose("up", "-d", "deployment-api")
        compose("up", "-d", "forgejo-db", "forgejo")
        wait_http(f"{FORGE_URL}/api/healthz", timeout=120)
        admin, password = ensure_admin(env)
        ensure_oauth_app(env, admin, password)
        compose("up", "-d", "--force-recreate", "woodpecker-server")
        wait_http(f"{WP_URL}/healthz", timeout=120, expected={200, 204})
        compose("up", "-d", "--force-recreate", "woodpecker-agent")
        forge = requests.Session()
        forge.auth = (admin, password)
        remote_id = ensure_repo(forge, admin, env)
        token = oauth_login_woodpecker(admin, password)
        persist_woodpecker_token(token)
        repo_id = activate_repo(token, remote_id, env)
        # Ensure the latest commit triggers a fresh pipeline after activation.
        stamp = str(int(time.time()))
        commit = upsert_file(
            forge,
            admin,
            PROJECT,
            "README.md",
            f"# Demo Project\n\nGit/CI workflow verification {stamp}\n",
            f"Trigger demo pipeline {stamp}",
        )
        pipeline = wait_pipeline(token, repo_id, commit, timeout=240)
        if str(pipeline.get("status", "")).lower() != "success":
            raise RuntimeError(f"pipeline did not succeed: {pipeline.get('status')}")
        schema = f"dev_{ASSET_SCHEMA}"
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not uc_table_exists():
            time.sleep(2)
        if not uc_table_exists():
            raise RuntimeError(f"expected Unity Catalog table platform.{schema}.{ASSET_TABLE} missing")
        RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
        RESULT_PATH.write_text(
            json.dumps(
                {
                    "projectRepository": f"{admin}/{PROJECT}",
                    "forgeRemoteId": remote_id,
                    "woodpeckerRepoId": repo_id,
                    "pipelineNumber": pipeline.get("number"),
                    "pipelineStatus": pipeline.get("status"),
                    "commit": commit,
                    "environment": "develop",
                    "table": f"platform.{schema}.{ASSET_TABLE}",
                },
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )
        rollback_demo(env)
        print(
            "GITCI-E2E-OK "
            f"repo={admin}/{PROJECT} pipeline={pipeline.get('number')} "
            f"status={pipeline.get('status')} table=platform.{schema}.{ASSET_TABLE}"
        )
        return 0
    except Exception as exc:  # noqa: BLE001 - never print secrets/tokens
        print(f"GITCI-E2E-FAILED {exc.__class__.__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
