from __future__ import annotations

from pathlib import Path

from alembic_platform.serving.portal import app as portal

ROOT = Path(__file__).resolve().parents[2]


class _Response:
    def __init__(self, status_code: int, payload: object) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


def _configure_portal(monkeypatch, tmp_path):
    token_file = tmp_path / "woodpecker.env"
    token_file.write_text(
        "WOODPECKER_FORGEJO_CLIENT=client\n"
        "WOODPECKER_FORGEJO_SECRET=secret\n"
        "WOODPECKER_TOKEN=wp-secret-token\n"
    )
    monkeypatch.setattr(portal, "FORGEJO_URL", "http://forgejo.test")
    monkeypatch.setattr(portal, "FORGEJO_PUBLIC_URL", "http://forgejo.localhost:13030")
    monkeypatch.setattr(portal, "FORGEJO_TOKEN", "")
    monkeypatch.setattr(portal, "FORGEJO_ADMIN_USER", "gitci-admin")
    monkeypatch.setattr(portal, "FORGEJO_ADMIN_PASSWORD", "forgejo-password")
    monkeypatch.setattr(portal, "WOODPECKER_URL", "http://woodpecker.test")
    monkeypatch.setattr(portal, "WOODPECKER_PUBLIC_URL", "http://127.0.0.1:13032")
    monkeypatch.setattr(portal, "WOODPECKER_TOKEN_FILE", token_file)
    monkeypatch.delenv("WOODPECKER_TOKEN", raising=False)
    return token_file


def test_portal_gitci_overview_lists_forgejo_repos_and_woodpecker_pipelines(
    monkeypatch, tmp_path
):
    _configure_portal(monkeypatch, tmp_path)
    calls = []

    def fake_get(url, *, headers=None, auth=None, timeout=None):
        calls.append({"url": url, "headers": dict(headers or {}), "auth": auth})
        if url.startswith("http://forgejo.test/api/v1/repos/search"):
            assert auth == ("gitci-admin", "forgejo-password")
            return _Response(
                200,
                {
                    "data": [
                        {
                            "full_name": "gitci-admin/demo-project",
                            "default_branch": "main",
                            "private": True,
                            "updated_at": "2026-12-21T10:00:00Z",
                        }
                    ]
                },
            )
        if url.startswith("http://woodpecker.test/api/user/repos"):
            assert headers["Authorization"] == "Bearer wp-secret-token"
            return _Response(
                200,
                [
                    {
                        "id": 7,
                        "full_name": "gitci-admin/demo-project",
                        "name": "demo-project",
                        "active": True,
                    }
                ],
            )
        if url.startswith("http://woodpecker.test/api/repos/7/pipelines"):
            assert headers["Authorization"] == "Bearer wp-secret-token"
            return _Response(
                200,
                [
                    {
                        "number": 12,
                        "status": "success",
                        "branch": "main",
                        "commit": "a" * 40,
                        "event": "push",
                        "created": 1797000000,
                    }
                ],
            )
        raise AssertionError(url)

    monkeypatch.setattr(portal.requests, "get", fake_get)
    status = portal.gitci_status()
    assert status["links"] == {
        "forgejo": "http://forgejo.localhost:13030",
        "woodpecker": "http://127.0.0.1:13032",
    }
    assert status["forgejo"]["reachable"] is True
    assert status["forgejo"]["repositories"][0]["fullName"] == "gitci-admin/demo-project"
    assert status["forgejo"]["repositories"][0]["url"] == (
        "http://forgejo.localhost:13030/gitci-admin/demo-project"
    )
    assert status["woodpecker"]["reachable"] is True
    assert status["woodpecker"]["repositories"][0]["id"] == 7
    assert status["woodpecker"]["pipelines"][0]["number"] == 12
    assert status["woodpecker"]["pipelines"][0]["status"] == "success"
    assert status["woodpecker"]["pipelines"][0]["repo"] == "gitci-admin/demo-project"
    assert "wp-secret-token" not in str(status)
    assert "forgejo-password" not in str(status)
    assert any("/api/v1/repos/search" in call["url"] for call in calls)

    html = portal.git_page()
    assert "Git and CI overview" in html
    assert "gitci-admin/demo-project" in html
    assert "http://forgejo.localhost:13030/gitci-admin/demo-project" in html
    assert "http://127.0.0.1:13032/repos/7/pipeline/12" in html
    assert "wp-secret-token" not in html
    assert "forgejo-password" not in html


def test_portal_gitci_overview_handles_missing_credentials_and_outages(
    monkeypatch, tmp_path
):
    _configure_portal(monkeypatch, tmp_path)
    monkeypatch.setattr(portal, "FORGEJO_TOKEN", "")
    monkeypatch.setattr(portal, "FORGEJO_ADMIN_PASSWORD", "")
    monkeypatch.setattr(portal, "WOODPECKER_TOKEN_FILE", tmp_path / "missing.env")

    def fail(*args, **kwargs):
        raise AssertionError("no provider call expected without configured credentials")

    monkeypatch.setattr(portal.requests, "get", fail)
    status = portal.gitci_status()
    assert status["forgejo"]["reachable"] is False
    assert status["forgejo"]["error"]
    assert status["woodpecker"]["reachable"] is False
    assert status["woodpecker"]["error"]
    html = portal.git_page()
    assert "http://forgejo.localhost:13030" in html
    assert "http://127.0.0.1:13032" in html
    assert "credentials not configured" in html or "token not configured" in html

    # Outage handling returns a reachable=false status without leaking tokens.
    _configure_portal(monkeypatch, tmp_path)
    monkeypatch.setattr(portal, "FORGEJO_TOKEN", "forgejo-secret-token")
    import requests

    def down(*args, **kwargs):
        raise requests.ConnectionError("connection refused with token=forgejo-secret-token")

    monkeypatch.setattr(portal.requests, "get", down)
    status = portal.gitci_status()
    assert status["forgejo"]["reachable"] is False
    assert "forgejo-secret-token" not in str(status)
    assert "wp-secret-token" not in str(status)


def test_landing_links_gitci_ui_and_native_forgejo_woodpecker(monkeypatch, tmp_path):
    original_arch = portal.ARCH
    portal.ARCH = ROOT / "system.arch.yaml"
    try:
        html = portal.landing()
    finally:
        portal.ARCH = original_arch
    assert 'href="/git"' in html
    assert "http://forgejo.localhost:13030" in html
    assert "http://127.0.0.1:13032" in html
    assert "Git and CI overview" in html or "Git &amp; CI overview" in html


def test_gitci_e2e_persists_woodpecker_api_token_and_portal_mounts_cache():
    script = (ROOT / "scripts" / "delivery" / "gitci_e2e.py").read_text()
    assert "WOODPECKER_TOKEN=" in script
    assert "woodpecker.env" in script
    compose = (ROOT / "compose" / "docker-compose.yml").read_text()
    for needle in (
        "FORGEJO_URL: http://forgejo:13030",
        "FORGEJO_ADMIN_USER: ${FORGEJO_ADMIN_USER:-gitci-admin}",
        "FORGEJO_ADMIN_PASSWORD: ${FORGEJO_ADMIN_PASSWORD:-change-me-forgejo-admin}",
        "WOODPECKER_URL: http://woodpecker-server:8000",
        "WOODPECKER_TOKEN_FILE: /config/gitci/woodpecker.env",
        "../.cache/gitci:/config/gitci:ro",
    ):
        assert needle in compose, needle


def test_local_credentials_page_covers_all_local_reference_logins():
    page = (ROOT / "docs" / "reference" / "local-credentials.md").read_text()
    for value in (
        "alice@data-platform.local",
        "`password`",
        "gitci-admin",
        "change-me-forgejo-admin",
        "change-me-grafana",
        "DataPlatform!2026",
        "change-me-cube-sql",
        "Portainer-12",
        "change-me-supabase-dashboard-password",
        "change-me-supabase-db-password",
        "anonymous",
        "control-plane-local-placeholder",
        "change-me-ucdb",
        "change-me-lakehouse",
        "change-me-control-plane-db",
        "change-me-deployment-db",
        "change-me-forgejo-db",
        "change-me-woodpecker-db",
        "change-me-registry",
        "change-me-marquez",
        "change-me-metabase",
        "change-me-openbao-dev-root-token",
    ):
        assert value in page, value
    assert "Local `.env` is the source of truth" in page
    nav = (ROOT / "zensical.toml").read_text()
    assert '"reference/local-credentials.md"' in nav
    verify = (ROOT / "compose" / "verify" / "docs" / "verify-docs.sh").read_text()
    assert "local-credentials" in verify
