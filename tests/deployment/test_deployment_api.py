from __future__ import annotations

import copy
import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from alembic_platform.core.authz import AuthError
from alembic_platform.deployment.app import create_app
from alembic_platform.deployment.engine import IssuedToken, PlatformDeploymentEngine
from alembic_platform.deployment.environments import EnvironmentConfigError, EnvironmentRouter, transform_desired_state
from alembic_platform.deployment.scopes import ScopeAuthorizer
from alembic_platform.deployment.store import MemoryDeploymentStore


ROOT = Path(__file__).resolve().parents[2]


class FakeResolver:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail = False

    def resolve(self, reference: str) -> str:
        self.calls.append(reference)
        if self.fail:
            raise RuntimeError("secret unavailable")
        return json.dumps(
            {
                "clientId": "product-orders-deploy",
                "clientSecret": "secret-value-never-leaked",
            }
        )


class FakeAdapter:
    def __init__(self) -> None:
        self.observed: dict[tuple, dict | None] = {}
        self.calls: list[tuple] = []
        self.fail = False

    @staticmethod
    def _state_key(state):
        if "catalog" in state and "schema" in state and "table" in state:
            return (state["catalog"], state["schema"], state["table"])
        topic = state.get("topic")
        if isinstance(topic, dict):
            return ("topic", topic.get("name"))
        if isinstance(topic, str):
            return ("topic", topic)
        return ("state", json.dumps(state, sort_keys=True))

    @staticmethod
    def _asset_key(asset):
        config = asset["configuration"]
        if asset["kind"] == "database":
            return (config["catalog"], config["schema"], config["table"])
        if asset["kind"] == "stream":
            return ("topic", config["topic"])
        return ("asset", asset["id"])

    def observe(self, asset, *, token, principal_aliases=None):
        return copy.deepcopy(self.observed.get(self._asset_key(asset)))

    def converge(self, desired, current, *, token, principal_aliases=None):
        self.calls.append((copy.deepcopy(desired), copy.deepcopy(current), token))
        if self.fail:
            raise RuntimeError("adapter exploded secret-value-never-leaked")
        if desired is None:
            self.observed.pop(self._state_key(current), None)
            return None
        new_key = self._state_key(desired)
        if current is not None:
            old_key = self._state_key(current)
            if old_key != new_key:
                self.observed.pop(old_key, None)
        self.observed[new_key] = copy.deepcopy(desired)
        return copy.deepcopy(desired)


class FakeAdapterMap:
    def __init__(self) -> None:
        self.adapters = {"database": FakeAdapter(), "stream": FakeAdapter()}

    def __call__(self, resolved_env):
        return self.adapters


def _config(tmp_path: Path) -> dict:
    return {
        "version": "1.0",
        "environments": {
            "develop": {
                "catalog": "platform",
                "schemaPrefix": "dev",
                "topicPrefix": "dev.",
                "servicePrincipal": "product-orders-deploy",
                "credentialsRef": "secret://platform/deployment/develop/credentials",
            },
            "uat": {
                "catalog": "platform_uat",
                "schemaPrefix": "uat",
                "topicPrefix": "uat.",
                "servicePrincipal": "product-orders-deploy",
                "credentialsRef": "secret://platform/deployment/uat/credentials",
            },
            "production": {
                "catalog": "platform",
                "schemaPrefix": "prod",
                "topicPrefix": "prod.",
                "servicePrincipal": "product-orders-deploy",
                "credentialsRef": "secret://platform/deployment/production/credentials",
            },
        },
        "scopes": [
            {
                "principal": "svc-platform",
                "projects": ["*"],
                "environments": ["*"],
                "actions": ["read", "plan", "apply", "rollback", "version.write"],
            },
            {
                "principal": "orders-develop-ci",
                "projects": ["orders"],
                "environments": ["develop"],
                "actions": ["read", "plan", "apply", "rollback", "version.write"],
            },
        ],
    }


def _token_claims():
    tokens = {
        "platform-token": {
            "sub": "svc-platform",
            "aud": "svc-platform",
            "iss": "http://dex:5556",
            "exp": int(time.time()) + 3600,
            "groups": [],
        },
        "orders-develop-token": {
            "sub": "orders-develop-ci",
            "aud": "orders-develop-ci",
            "iss": "http://dex:5556",
            "exp": int(time.time()) + 3600,
            "groups": [],
        },
    }

    def verify(token: str, **kwargs):
        if token not in tokens:
            raise AuthError(401, "invalid or expired bearer token")
        return tokens[token]

    return verify


def _asset(asset_id="orders-db", kind="database", **config_overrides):
    if kind == "database":
        config = {"catalog": "ignored", "schema": "orders", "table": "trips"}
        config.update(config_overrides)
    else:
        config = {"topic": "orders.events", "retention": "7 days", "partitions": 1}
        config.update(config_overrides)
    return {
        "id": asset_id,
        "name": "Orders DB",
        "kind": kind,
        "description": "demo",
        "owner": "orders-team",
        "classification": "internal",
        "freshnessSla": "24 hours",
        "schemaVersion": "1.0.0",
        "contract": "CONTRACT-ORDERS-V1",
        "projectProfile": "deployer",
        "servicePrincipal": "product-orders-deploy",
        "configuration": config,
        "trust": {"status": "published"},
    }


def _desired(asset_id="orders-db", kind="database", **config_overrides):
    return {
        "project": "orders",
        "workspace": "production",
        "assets": [_asset(asset_id, kind, **config_overrides)],
    }


def _client(tmp_path, adapter_map=None, resolver=None):
    cfg = _config(tmp_path)
    resolver = resolver or FakeResolver()
    router = EnvironmentRouter(config=cfg, secret_resolver=resolver)
    store = MemoryDeploymentStore()
    adapter_map = adapter_map or FakeAdapterMap()

    def token_provider(resolved_env):
        return IssuedToken(token="dex-token", subject="dex-subject-orders")

    engine = PlatformDeploymentEngine(
        store,
        router,
        adapters_provider=adapter_map,
        token_provider=token_provider,
    )
    app = create_app(
        store=store,
        router=router,
        engine=engine,
        verify_token_fn=_token_claims(),
        scope_authorizer=ScopeAuthorizer(cfg["scopes"]),
    )
    return TestClient(app), store, router, adapter_map, resolver


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_deployment_api_plan_apply_idempotency_stale_plan_rollback_and_scope(tmp_path):
    client, store, router, adapter_map, resolver = _client(tmp_path)
    adapter = adapter_map.adapters["database"]
    assert client.get("/health").status_code == 200
    body = _desired()
    payload = {
        "projectId": "orders",
        "workspaceId": "orders-prod",
        "action": "plan",
        "desiredState": body,
        "source": {
            "provider": "forgejo",
            "repository": "orders/orders-project",
            "commitSha": "a" * 40,
            "pipelineRunId": "run-1",
        },
        "idempotencyKey": "plan-1",
    }
    assert client.post("/api/v1/environments/develop/deployments", json=payload).status_code == 401
    # Cross-project and cross-environment are denied for the scoped orders/develop token.
    wrong_project = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={**payload, "projectId": "catalog", "idempotencyKey": "wrong-project"},
    )
    assert wrong_project.status_code == 403
    wrong_env = client.post(
        "/api/v1/environments/production/deployments",
        headers=auth("orders-develop-token"),
        json=payload,
    )
    assert wrong_env.status_code == 403
    # Environment router resolved credentials through the secret resolver.
    assert resolver.calls == []

    planned = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json=payload,
    )
    assert planned.status_code == 201, planned.text
    plan_record = planned.json()
    assert plan_record["environment"] == "develop"
    assert plan_record["status"] == "planned"
    assert plan_record["planHash"]
    assert plan_record["source"]["commitSha"] == "a" * 40
    assert plan_record["replayed"] is False
    assert resolver.calls and resolver.calls[0].startswith("secret://platform/")
    assert "secret-value-never-leaked" not in planned.text
    plan_step = plan_record["plan"]["steps"][0]
    assert plan_step["operation"] == "create"
    assert plan_step["afterState"]["catalog"] == "platform"
    assert plan_step["afterState"]["schema"] == "dev_orders"
    assert plan_step["assetId"] == "develop--orders-db"
    assert plan_step["afterState"]["grants"] == {"product-orders-deploy": ["SELECT"]}
    assert plan_record["steps"] == plan_record["plan"]["steps"]

    # Idempotent replay returns the same deployment without re-planning.
    replay = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json=payload,
    )
    assert replay.status_code == 200
    assert replay.json()["id"] == plan_record["id"]
    assert replay.json()["replayed"] is True
    # Same idempotency key with a different request is a conflict.
    conflict = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={**payload, "workspaceId": "different"},
    )
    assert conflict.status_code == 409

    # Apply with the planned hash succeeds.
    apply_payload = {
        **payload,
        "action": "apply",
        "planHash": plan_record["planHash"],
        "idempotencyKey": "apply-1",
    }
    applied = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json=apply_payload,
    )
    assert applied.status_code == 201, applied.text
    applied_record = applied.json()
    assert applied_record["status"] == "applied"
    assert applied_record["planHash"] == plan_record["planHash"]
    assert adapter.calls and adapter.calls[-1][0]["schema"] == "dev_orders"
    assert adapter.observed[("platform", "dev_orders", "trips")]["schema"] == "dev_orders"
    audit_actions = [event["action"] for event in store.list_audit_events()]
    assert "deployment.planned" in audit_actions
    assert "deployment.applied" in audit_actions
    assert "secret-value-never-leaked" not in json.dumps(store.list_audit_events())

    # A stale plan hash is rejected after desired state changes; no second write.
    calls_before = len(adapter.calls)
    stale_payload = {
        **apply_payload,
        "desiredState": _desired(table="changed_table"),
        "idempotencyKey": "apply-stale",
    }
    stale = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json=stale_payload,
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "plan_stale"
    assert len(adapter.calls) == calls_before

    # Idfresh apply with changed state updates the resource.
    fresh_plan = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={
            **payload,
            "desiredState": _desired(table="changed_table"),
            "idempotencyKey": "plan-2",
        },
    ).json()
    applied_two = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={
            **apply_payload,
            "desiredState": _desired(table="changed_table"),
            "planHash": fresh_plan["planHash"],
            "idempotencyKey": "apply-2",
        },
    )
    assert applied_two.status_code == 201, applied_two.text
    assert adapter.calls[-1][0]["table"] == "changed_table"

    # Rollback removes what the latest apply created.
    rolled = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={
            "projectId": "orders",
            "workspaceId": "orders-prod",
            "action": "rollback",
            "source": payload["source"],
            "idempotencyKey": "rollback-1",
        },
    )
    assert rolled.status_code == 201, rolled.text
    rolled_record = rolled.json()
    assert rolled_record["status"] == "rolled_back"
    assert set(adapter.observed) == {("platform", "dev_orders", "trips")}
    assert any(
        event["action"] == "deployment.rolled_back"
        for event in store.list_audit_events()
    )

    # GET deployment enforces scope and returns stored state.
    fetched = client.get(
        f"/api/v1/environments/develop/deployments/{applied_record['id']}",
        headers=auth("orders-develop-token"),
    )
    assert fetched.status_code == 200
    assert fetched.json()["id"] == applied_record["id"]
    assert client.get(
        f"/api/v1/environments/production/deployments/{applied_record['id']}",
        headers=auth("orders-develop-token"),
    ).status_code == 404
    assert client.get(
        f"/api/v1/environments/develop/deployments/{applied_record['id']}",
        headers=auth("platform-token"),
    ).status_code == 200


def test_deployment_versions_are_immutable_and_can_drive_deployments(tmp_path):
    client, store, router, adapter_map, _resolver = _client(tmp_path)
    version_body = {"desiredState": _desired(), "metadata": {"note": "ui-managed"}}
    assert client.put(
        "/api/v1/projects/orders/versions/1",
        json=version_body,
    ).status_code == 401
    stored = client.put(
        "/api/v1/projects/orders/versions/1",
        headers=auth("orders-develop-token"),
        json=version_body,
    )
    assert stored.status_code == 201, stored.text
    version = stored.json()
    assert version["projectId"] == "orders"
    assert version["version"] == "1"
    assert len(version["sha256"]) == 64
    assert "desiredState" in version
    duplicate = client.put(
        "/api/v1/projects/orders/versions/1",
        headers=auth("orders-develop-token"),
        json=version_body,
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["sha256"] == version["sha256"]
    conflict = client.put(
        "/api/v1/projects/orders/versions/1",
        headers=auth("orders-develop-token"),
        json={"desiredState": _desired(table="different")},
    )
    assert conflict.status_code == 409
    forbidden = client.put(
        "/api/v1/projects/catalog/versions/1",
        headers=auth("orders-develop-token"),
        json={"desiredState": _desired()},
    )
    assert forbidden.status_code == 403
    fetched = client.get(
        "/api/v1/projects/orders/versions/1",
        headers=auth("orders-develop-token"),
    )
    assert fetched.status_code == 200
    assert fetched.json()["sha256"] == version["sha256"]

    planned = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={
            "projectId": "orders",
            "workspaceId": "orders-prod",
            "action": "plan",
            "versionRef": "orders@1",
            "idempotencyKey": "version-plan-1",
        },
    )
    assert planned.status_code == 201, planned.text
    record = planned.json()
    assert record["versionRef"] == "orders@1"
    assert record["plan"]["steps"][0]["afterState"]["schema"] == "dev_orders"


def test_environment_router_transforms_and_fails_closed_on_secret_resolution(tmp_path):
    resolver = FakeResolver()
    router = EnvironmentRouter(config=_config(tmp_path), secret_resolver=resolver)
    resolved = router.resolve("develop")
    assert resolved["catalog"] == "platform"
    assert resolved["credentials"] == {
        "clientId": "product-orders-deploy",
        "clientSecret": "secret-value-never-leaked",
    }
    assert resolver.calls == ["secret://platform/deployment/develop/credentials"]

    desired = {
        "project": "orders",
        "assets": [
            _asset("db", "database", schema="sales"),
            _asset("evt", "stream", topic="sales.events"),
            {
                **_asset("log", "logging", dataset="platform.orders", retention="7 days"),
                "configuration": {
                    "dataset": "platform.orders",
                    "retention": "7 days",
                    "redactionPolicy": "standard",
                },
            },
        ],
    }
    transformed = transform_desired_state("develop", desired, resolved)
    assets = {item["id"]: item for item in transformed["assets"]}
    assert set(assets) == {"develop--db", "develop--evt", "develop--log"}
    assert assets["develop--db"]["configuration"]["schema"] == "dev_sales"
    assert assets["develop--db"]["configuration"]["catalog"] == "platform"
    assert assets["develop--db"]["servicePrincipal"] == "product-orders-deploy"
    assert assets["develop--evt"]["configuration"]["topic"] == "dev.sales.events"
    assert assets["develop--evt"]["configuration"]["schemaSubject"] == "dev.sales.events-value"
    assert assets["develop--log"]["configuration"]["dataset"] == "platform.develop-orders"

    # Project manifest with workspaces picks the matching environment workspace.
    manifest = {
        "apiVersion": "control-plane.data-platform/v1alpha1",
        "kind": "Project",
        "metadata": {"name": "orders", "owner": "team"},
        "spec": {
            "projectProfile": "deployer",
            "workspaces": [
                {"name": "dev", "environment": "develop", "assets": [_asset("db", "database")]},
                {"name": "prod", "environment": "production", "assets": [_asset("db2", "database")]},
            ],
        },
    }
    resolved_prod = router.resolve("production")
    manifest_assets = transform_desired_state("production", manifest, resolved_prod)["assets"]
    assert manifest_assets[0]["id"] == "production--db2"
    assert manifest_assets[0]["configuration"]["schema"] == "prod_orders"

    resolver.fail = True
    with pytest.raises(Exception, match="secret|unavailable"):
        router.resolve("uat")
    with pytest.raises(EnvironmentConfigError):
        EnvironmentRouter(config={"version": "1.0", "environments": {}, "scopes": []})
    # Inline secrets in desired state fail closed.
    resolver.fail = False
    with pytest.raises(Exception, match="secret|inline"):
        transform_desired_state(
            "develop",
            {
                "project": "orders",
                "assets": [
                    {
                        **_asset("bad", "database"),
                        "configuration": {
                            "catalog": "x",
                            "schema": "y",
                            "table": "z",
                            "password": "do-not-accept",
                        },
                    }
                ],
            },
            resolved,
        )


def test_scope_authorizer_supports_claim_scopes_and_fails_closed():
    authorizer = ScopeAuthorizer(_config(Path("."))["scopes"])
    claims = {
        "sub": "ci-runner",
        "aud": "ci-runner",
        "deployment_scopes": ["orders:develop:plan", "orders:develop:apply"],
    }
    authorizer.require(claims, project_id="orders", environment="develop", action="plan")
    authorizer.require(claims, project_id="orders", environment="develop", action="apply")
    with pytest.raises(AuthError) as denied:
        authorizer.require(claims, project_id="orders", environment="production", action="apply")
    assert denied.value.status_code == 403
    with pytest.raises(AuthError):
        authorizer.require(claims, project_id="orders", environment="develop", action="rollback")
    with pytest.raises(AuthError):
        authorizer.require({"sub": "nobody"}, project_id="orders", environment="develop", action="plan")


def test_rollback_skips_latest_noop_apply_and_reverts_last_reversible_deployment(tmp_path):
    client, _store, _router, adapter_map, _resolver = _client(tmp_path)
    adapter = adapter_map.adapters["database"]
    source = {"provider": "forgejo", "repository": "orders/orders-project"}
    base = {
        "projectId": "orders",
        "workspaceId": "orders-ws",
        "desiredState": _desired(),
        "source": source,
    }
    plan = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={**base, "action": "plan", "idempotencyKey": "n-plan"},
    ).json()
    applied = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={
            **base,
            "action": "apply",
            "planHash": plan["planHash"],
            "idempotencyKey": "n-apply-1",
        },
    )
    assert applied.status_code == 201, applied.text
    assert ("platform", "dev_orders", "trips") in adapter.observed
    # A second apply of the same desired state is all-noop yet marked applied.
    plan_two = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={**base, "action": "plan", "idempotencyKey": "n-plan-2"},
    ).json()
    noop = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={
            **base,
            "action": "apply",
            "planHash": plan_two["planHash"],
            "idempotencyKey": "n-apply-2",
        },
    )
    assert noop.status_code == 201, noop.text
    assert noop.json()["plan"]["steps"][0]["operation"] == "noop"
    rolled = client.post(
        "/api/v1/environments/develop/deployments",
        headers=auth("orders-develop-token"),
        json={
            "projectId": "orders",
            "workspaceId": "orders-ws",
            "action": "rollback",
            "source": source,
            "idempotencyKey": "n-rollback",
        },
    )
    assert rolled.status_code == 201, rolled.text
    assert rolled.json()["status"] == "rolled_back"
    assert adapter.observed == {}
