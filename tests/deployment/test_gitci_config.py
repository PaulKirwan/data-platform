from __future__ import annotations

from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_deployment_environment_config_matches_contract_and_scopes():
    schema = yaml.safe_load((ROOT / "contracts/delivery/deployment-environment.schema.json").read_text())
    config = yaml.safe_load((ROOT / "config/deployment/deployment.yaml").read_text())
    jsonschema.validate(config, schema)
    assert set(config["environments"]) == {"develop", "uat", "production"}
    assert all(
        env["credentialsRef"].startswith("secret://platform/deployment/")
        for env in config["environments"].values()
    )
    scopes = {item["principal"]: item for item in config["scopes"]}
    assert "svc-control-plane" in scopes
    assert "woodpecker-demo" in scopes
    orders = scopes["product-orders-deploy"]
    assert orders["projects"] == ["orders"]
    assert orders["environments"] == ["develop"]


def test_gitci_compose_profile_dex_broker_and_demo_template():
    compose_text = (ROOT / "compose/docker-compose.yml").read_text()
    for needle in (
        "forgejo-db:",
        "codeberg.org/forgejo/forgejo:12.0.0",
        "woodpecker-server:",
        "woodpeckerci/woodpecker-server:v3.21.0",
        "woodpecker-agent:",
        "woodpeckerci/woodpecker-agent:v3.21.0",
        'profiles: ["gitci"]',
        'FORGEJO__webhook__ALLOWED_HOST_LIST: woodpecker-server,127.0.0.1,localhost',
        "WOODPECKER_BACKEND_DOCKER_NETWORK: data-platform_default",
        "deployment-api:",
        "deployment-secret-init:",
        "KEYVAULT_ALLOWED_PREFIXES: control-plane/,platform/",
    ):
        assert needle in compose_text, needle
    # The Docker runner is loopback-only in the dedicated profile (no published ports).
    import re

    agent_section = compose_text.split("  woodpecker-agent:", 1)[1]
    agent_section = re.split(r"\n  [a-z][a-z0-9-]*:", agent_section, maxsplit=1)[0]
    assert "ports:" not in agent_section
    assert "/var/run/docker.sock:/var/run/docker.sock" in agent_section

    dex_template = yaml.safe_load((ROOT / "iac/catalog/dex/config.template.yaml").read_text())
    clients = {client["id"] for client in dex_template["staticClients"]}
    assert {"svc-control-plane", "woodpecker-demo", "forgejo", "woodpecker"} <= clients
    entrypoint = (ROOT / "iac/catalog/dex/entrypoint.sh").read_text()
    for secret in (
        "DEX_CONTROL_PLANE_SERVICE_CLIENT_SECRET",
        "DEX_WOODPECKER_DEMO_CLIENT_SECRET",
        "DEX_FORGEJO_CLIENT_SECRET",
        "DEX_WOODPECKER_CLIENT_SECRET",
    ):
        assert secret in entrypoint
    env_example = (ROOT / "compose/.env.example").read_text()
    for key in (
        "DEPLOYMENT_DB_USER",
        "DEX_CONTROL_PLANE_SERVICE_CLIENT_SECRET",
        "WOODPECKER_AGENT_SECRET",
        "FORGEJO_ADMIN_PASSWORD",
    ):
        assert key in env_example

    template = (ROOT / "templates/project/woodpecker.yaml").read_text()
    assert "python -m alembic_platform.deployment.cli" in template
    assert "from_secret: deployment_client_secret" in template
    assert "data-platform/deployment-api:latest" in template
    assert (ROOT / "scripts/delivery/gitci_e2e.py").is_file()
    assert (ROOT / "docs/evidence/project-git-deployment.md").is_file()
