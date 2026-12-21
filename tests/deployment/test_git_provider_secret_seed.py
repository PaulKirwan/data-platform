from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "delivery" / "seed_git_provider_secrets.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("seed_git_provider_secrets", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def test_seed_git_provider_secrets_writes_configured_refs_without_printing_values(capsys):
    module = _load_script()
    requests: list[tuple[str, str, str]] = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"{}"

    def opener(request, timeout=5):
        requests.append((request.full_url, request.get_method(), request.data.decode()))
        return Response()

    seeded = module.seed_git_provider_secrets(
        base_url="http://openbao.test",
        root_token="root-token-value",
        secrets={
            "GIT_FORGEJO_TOKEN": "forgejo-secret-value",
            "GIT_GITEA_TOKEN": "",
        },
        opener=opener,
    )
    assert seeded == ["control-plane/git/forgejo/token"]
    assert len(requests) == 1
    url, method, raw_body = requests[0]
    assert method == "POST"
    assert url == "http://openbao.test/v1/secret/data/control-plane/git/forgejo/token"
    assert json.loads(raw_body) == {
        "data": {"value": "forgejo-secret-value"}
    }
    captured = capsys.readouterr()
    assert "forgejo-secret-value" not in captured.out + captured.err
    assert "root-token-value" not in captured.out + captured.err


def test_seed_git_provider_secrets_skips_when_unconfigured():
    module = _load_script()

    def opener(*args, **kwargs):
        raise AssertionError("no OpenBao request expected without configured tokens")

    assert (
        module.seed_git_provider_secrets(
            base_url="http://openbao.test",
            root_token="root-token-value",
            secrets={"GIT_FORGEJO_TOKEN": "", "GIT_GITEA_TOKEN": "  "},
            opener=opener,
        )
        == []
    )


def test_gitci_compose_wires_git_provider_secret_init_and_env_reference():
    compose = (ROOT / "compose" / "docker-compose.yml").read_text()
    for needle in (
        "git-provider-secret-init:",
        "seed_git_provider_secrets.py",
        "GIT_FORGEJO_TOKEN: ${GIT_FORGEJO_TOKEN:-}",
        "OPENBAO_DEV_ROOT_TOKEN: ${OPENBAO_DEV_ROOT_TOKEN:-change-me-openbao-dev-root-token}",
    ):
        assert needle in compose, needle
    env_example = (ROOT / "compose" / ".env.example").read_text()
    assert "GIT_FORGEJO_TOKEN" in env_example
    assert "control-plane/git/forgejo/token" in env_example
    script = SCRIPT.read_text()
    assert "control-plane/git/forgejo/token" in script
