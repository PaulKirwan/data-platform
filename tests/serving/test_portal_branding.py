"""Portal branding and technology-icon resolution tests (DEC-DP-034)."""
from __future__ import annotations

from pathlib import Path

from alembic_platform.serving.portal import app as portal

ROOT = Path(__file__).resolve().parents[2]


def _gallery_by_id():
    original = portal.ARCH
    portal.ARCH = ROOT / "system.arch.yaml"
    try:
        return {tile["id"]: tile for tile in portal.gallery()}
    finally:
        portal.ARCH = original


def test_known_containers_resolve_to_technology_specific_icons():
    tiles = _gallery_by_id()
    expected = {
        "SYS-DATA-PLATFORM.CNT-LAKEHOUSE": "/static/icons/iceberg.svg",
        "SYS-DATA-PLATFORM.CNT-KAFKA": "/static/icons/apachekafka.svg",
        "SYS-DATA-PLATFORM.CNT-SPARK": "/static/icons/apachespark.svg",
        "SYS-DATA-PLATFORM.CNT-TRINO": "/static/icons/trino.svg",
        "SYS-DATA-PLATFORM.CNT-PORTAINER": "/static/icons/portainer.svg",
        "SYS-DATA-PLATFORM.CNT-KEYVAULT": "/static/icons/keyvault.svg",
        "SYS-DATA-PLATFORM.CNT-SOURCECONTROL": "/static/icons/forgejo.svg",
        "SYS-DATA-PLATFORM.CNT-CICD": "/static/icons/woodpecker.svg",
        "SYS-DATA-PLATFORM.CNT-DEPLOYMENT": "/static/icons/deployment.svg",
    }
    for container_id, url in expected.items():
        assert tiles[container_id]["icon_url"] == url

    urls = {tile["icon_url"] for tile in tiles.values()}
    assert len(urls) >= 20, f"expected distinct technology icons, got {sorted(urls)}"
    assert all(url.startswith("/static/icons/") for url in urls), urls

    for url in urls:
        assert (portal.STATIC / url.removeprefix("/static/")).is_file(), url


def test_unknown_container_falls_back_to_alembic_platform_logo(tmp_path):
    original_static = portal.STATIC
    portal.STATIC = original_static
    try:
        slug = portal.icon_for(
            {
                "id": "SYS-DATA-PLATFORM.CNT-UNKNOWN",
                "name": "Mystery Component",
                "tech_stack": ["UnknownTech"],
            }
        )
        assert slug == "alembic-logo"
        assert portal.icon_url_for(slug) == "/static/alembic-logo.png"
    finally:
        portal.STATIC = original_static


def test_landing_page_uses_platform_logo_in_header_and_favicon():
    original = portal.ARCH
    portal.ARCH = ROOT / "system.arch.yaml"
    try:
        html = portal.landing()
    finally:
        portal.ARCH = original
    assert 'href="/static/alembic-logo.png"' in html
    assert 'class="brand-logo"' in html
    assert 'src="/static/alembic-logo.png"' in html
    assert (portal.STATIC / "alembic-logo.png").is_file()
