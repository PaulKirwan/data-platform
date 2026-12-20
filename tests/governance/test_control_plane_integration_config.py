"""Config tests for local control-plane OIDC identities and UC provisioning."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_dex_template_exposes_groups_pkce_and_product_service_principals():
    template = yaml.safe_load((ROOT / "iac/catalog/dex/config.template.yaml").read_text())
    oauth2 = template["oauth2"]
    assert "password" in oauth2["grantTypes"]
    assert oauth2["passwordConnector"] == "local"
    assert template["enablePasswordDB"] is True

    users = {user["preferredUsername"]: user for user in template["staticPasswords"]}
    assert {"alice", "bob", "carol", "viewer"}.issubset(users)
    assert users["alice"]["groups"] == ["product-builders"]
    assert users["bob"]["groups"] == ["product-deployers"]
    assert users["carol"]["groups"] == ["platform-approvers"]
    assert users["viewer"]["groups"] == ["platform-viewers"]

    clients = {client["id"]: client for client in template["staticClients"]}
    ui = clients["control-plane"]
    assert ui["public"] is True
    assert "http://127.0.0.1:8101/callback" in ui["redirectURIs"]
    deploy = clients["product-orders-deploy"]
    assert deploy["clientCredentialsClaims"]["groups"] == ["product-deployers"]
    runtime = clients["product-orders-runtime"]
    assert runtime["clientCredentialsClaims"]["groups"] == ["product-runtimes"]


def test_compose_scripts_and_env_cover_product_principals():
    compose = (ROOT / "compose/docker-compose.yml").read_text()
    env_example = (ROOT / "compose/.env.example").read_text()
    provision = (ROOT / "compose/init/governance/provision-uc-authz.sh").read_text()
    verify = (ROOT / "compose/verify/governance/verify-idp.sh").read_text()
    entrypoint = (ROOT / "iac/catalog/dex/entrypoint.sh").read_text()

    for name in (
        "DEX_PRODUCT_ORDERS_DEPLOY_CLIENT_SECRET",
        "DEX_PRODUCT_ORDERS_RUNTIME_CLIENT_SECRET",
        "DEX_PRODUCT_CATALOG_DEPLOY_CLIENT_SECRET",
        "DEX_PRODUCT_CATALOG_RUNTIME_CLIENT_SECRET",
        "DEX_PRODUCT_ANALYTICS_DEPLOY_CLIENT_SECRET",
        "DEX_PRODUCT_ANALYTICS_RUNTIME_CLIENT_SECRET",
    ):
        assert name in compose
        assert name in env_example
        assert name in entrypoint

    assert "product-orders-deploy" in provision
    assert "product-orders-runtime" in provision
    assert "product-orders-deploy" in verify
    assert "groups" in verify
    assert "control-plane" in verify
