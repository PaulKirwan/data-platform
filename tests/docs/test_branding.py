"""Platform logo and documentation-site branding tests (DEC-DP-034)."""
from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_zensical_uses_platform_logo_and_favicon():
    config = tomllib.loads((ROOT / "zensical.toml").read_text(encoding="utf-8"))
    theme = config["project"]["theme"]
    assert theme["logo"] == "assets/alembic-logo.png"
    assert theme["favicon"] == "assets/alembic-logo.png"
    logo = ROOT / "docs" / "assets" / "alembic-logo.png"
    assert logo.is_file()
    assert logo.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_portal_and_docs_share_the_platform_logo():
    docs_logo = ROOT / "docs" / "assets" / "alembic-logo.png"
    portal_logo = (
        ROOT / "src" / "alembic_platform" / "serving" / "portal" / "static"
        / "alembic-logo.png"
    )
    assert portal_logo.is_file()
    assert portal_logo.read_bytes() == docs_logo.read_bytes()
