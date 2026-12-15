"""Platform Portal (CNT-PORTAL).

Unified landing page and read-only configuration registry:
  * GET /               system overview, component gallery (flip tiles) and
                        navigation cards
  * GET /api/overview   JSON overview (counts, statuses, links)
  * GET /api/gallery    JSON gallery tiles (name, technology, icon, role)
  * GET /api/config     per-container compose config (env KEYS only, values
                        redacted), sidecar metadata and the version matrix
  * GET /api/versions   parsed version matrix
  * GET /static/icons/  vendored technology icons used by the gallery

Loopback-only. The control plane (CMP-CONTROL) is designed but not enabled:
actions stay read-only until the IdP/RBAC phase (DEC-DP-018/020).

ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL"
ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW"
ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-GALLERY"
ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONFIG"
@arch-rel: REL-PORTAL-TELEMETRY-01
"""
from __future__ import annotations

import os
import re
from html import escape
from pathlib import Path

import yaml
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from apps.telemetry import install_fastapi

ARCH = Path(os.environ.get("ARCH_FILE", "/config/system.arch.yaml"))
COMPOSE = Path(os.environ.get("COMPOSE_FILE", "/config/docker-compose.yml"))
VERSIONS = Path(os.environ.get("VERSIONS_FILE", "/config/versions.md"))
STATIC = Path(__file__).resolve().parent / "static"

LINKS = {
    "Documentation site": os.environ.get("DOCS_URL", "http://127.0.0.1:8086"),
    "Cube semantic API": os.environ.get("CUBE_URL", "http://127.0.0.1:14000"),
    "Trino query UI": os.environ.get("TRINO_URL", "http://127.0.0.1:8085"),
    "Dagster orchestration": os.environ.get("DAGSTER_URL", "http://127.0.0.1:13002"),
    "Metabase BI": os.environ.get("METABASE_URL", "http://127.0.0.1:13001"),
    "Grafana dashboards": os.environ.get("GRAFANA_URL", "http://127.0.0.1:13000"),
    "Bi-temporal view": os.environ.get(
        "BITEMPORAL_URL", "http://127.0.0.1:13000/d/platform-bitemporal"
    ),
    "Jupyter notebooks": os.environ.get("JUPYTER_URL", "http://127.0.0.1:8888"),
    "Object-store console": os.environ.get("SILO_URL", "http://127.0.0.1:9001"),
    "Curated Data API docs": os.environ.get("SERVING_URL", "http://127.0.0.1:8002/docs"),
    "Semantic API docs": os.environ.get("SEMANTIC_URL", "http://127.0.0.1:8001/docs"),
    "Ontology API docs": os.environ.get("ONTOLOGY_URL", "http://127.0.0.1:8004/docs"),
    "Livy job server": os.environ.get("LIVY_URL", "http://127.0.0.1:8998"),
    "Unity Catalog API": os.environ.get(
        "UC_URL", "http://127.0.0.1:18080/api/2.1/unity-catalog/catalogs"
    ),
}

# One icon per container. Unknown technologies fall through to keyword rules
# and finally to the platform glyph, so a new container never renders broken.
ICON_BY_ID = {
    "SYS-DATA-PLATFORM.CNT-LAKEHOUSE": "iceberg",
    "SYS-DATA-PLATFORM.CNT-KAFKA": "apachekafka",
    "SYS-DATA-PLATFORM.CNT-UC": "unitycatalog",
    "SYS-DATA-PLATFORM.CNT-SPARK": "apachespark",
    "SYS-DATA-PLATFORM.CNT-KYUUBI": "kyuubi",
    "SYS-DATA-PLATFORM.CNT-FLINK": "apacheflink",
    "SYS-DATA-PLATFORM.CNT-ORCH": "dagster",
    "SYS-DATA-PLATFORM.CNT-INGEST": "fastapi",
    "SYS-DATA-PLATFORM.CNT-PIPELINES": "apachespark",
    "SYS-DATA-PLATFORM.CNT-SERVING": "fastapi",
    "SYS-DATA-PLATFORM.CNT-SEMANTIC": "ossie",
    "SYS-DATA-PLATFORM.CNT-ONTOLOGY": "sqlite",
    "SYS-DATA-PLATFORM.CNT-EVENTAPPS": "apachekafka",
    "SYS-DATA-PLATFORM.CNT-NOTEBOOKS": "jupyter",
    "SYS-DATA-PLATFORM.CNT-TELEMETRY": "opentelemetry",
    "SYS-DATA-PLATFORM.CNT-GRAFANA": "grafana",
    "SYS-DATA-PLATFORM.CNT-METRICS": "prometheus",
    "SYS-DATA-PLATFORM.CNT-PORTAL": "portal",
    "SYS-DATA-PLATFORM.CNT-DOCS": "docs",
    "SYS-DATA-PLATFORM.CNT-CUBE": "cube",
    "SYS-DATA-PLATFORM.CNT-METABASE": "metabase",
    "SYS-DATA-PLATFORM.CNT-AGENTS": "agents",
    "SYS-DATA-PLATFORM.CNT-CHAOS": "docker",
    "SYS-DATA-PLATFORM.CNT-IDP": "openid",
}

ICON_RULES = (
    ("kafka", "apachekafka"),
    ("flink", "apacheflink"),
    ("spark", "apachespark"),
    ("iceberg", "iceberg"),
    ("kyuubi", "kyuubi"),
    ("unity catalog", "unitycatalog"),
    ("dagster", "dagster"),
    ("grafana", "grafana"),
    ("prometheus", "prometheus"),
    ("opentelemetry", "opentelemetry"),
    ("jupyter", "jupyter"),
    ("sqlite", "sqlite"),
    ("minio", "minio"),
    ("silo", "minio"),
    ("fastapi", "fastapi"),
    ("docker", "docker"),
    ("openid", "openid"),
    ("dex", "openid"),
    ("ossie", "ossie"),
    ("python", "python"),
)

app = FastAPI(title="Platform Portal")
install_fastapi(app, "portal", "SYS-DATA-PLATFORM.CNT-PORTAL")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


def load_arch() -> dict:
    return yaml.safe_load(ARCH.read_text())["system"]


def load_compose() -> dict:
    return yaml.safe_load(COMPOSE.read_text()).get("services", {})


def compose_arch_ids() -> dict[str, str]:
    """Map compose service name -> container ArchID parsed from comments."""
    mapping: dict[str, str] = {}
    current = None
    for line in COMPOSE.read_text().splitlines():
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if m:
            current = m.group(1)
            continue
        m = re.match(r"^\s+# ArchID = \"(\S+)\"\s*$", line)
        if m and current:
            arch_id = m.group(1)
            if ".CMP-" not in arch_id:
                mapping.setdefault(current, arch_id)
    return mapping


def parse_versions() -> list[dict]:
    rows = []
    if not VERSIONS.exists():
        return rows
    for line in VERSIONS.read_text().splitlines():
        if not line.startswith("| "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2 or cells[0].startswith(":") or cells[0] in ("Component",):
            continue
        rows.append({"component": cells[0], "version": cells[1], "notes": cells[2] if len(cells) > 2 else ""})
    return rows


SECRET_KEY_RE = re.compile(
    r"(PASSWORD|SECRET|TOKEN|CREDENTIAL|ACCESS_KEY|PRIVATE_KEY)", re.IGNORECASE
)


def redact_env_keys(keys: list[str]) -> dict:
    """Never expose secret key *names*: values were already omitted."""
    public = [k for k in keys if not SECRET_KEY_RE.search(k)]
    secrets = [k for k in keys if SECRET_KEY_RE.search(k)]
    return {
        "environment_keys": public,
        "secret_key_count": len(secrets),
        "secret_keys": ["<redacted:secret>"] * len(secrets),
    }


def icon_for(container: dict) -> str:
    """Resolve a technology icon slug for a container, with safe fallback."""
    slug = ICON_BY_ID.get(container.get("id", ""))
    if not slug:
        blob = " ".join(
            [container.get("name", ""), *container.get("tech_stack", [])]
        ).lower()
        slug = next((candidate for needle, candidate in ICON_RULES if needle in blob), "platform")
    return slug if (STATIC / "icons" / f"{slug}.svg").is_file() else "platform"


def summarize(text: str, limit: int = 42) -> str:
    """Short role overview for a flip tile; full text stays in the API."""
    text = " ".join(text.split())
    sentences = re.split(r"(?<=[.!?])\s+", text)
    summary = " ".join(sentences[:2])
    words = summary.split()
    if len(words) > limit:
        summary = " ".join(words[:limit]).rstrip(",;:") + "…"
    return summary


def gallery() -> list[dict]:
    tiles = []
    for container in load_arch().get("containers", []):
        slug = icon_for(container)
        description = " ".join((container.get("description") or "").split())
        tiles.append(
            {
                "id": container["id"],
                "name": container["name"],
                "description": description,
                "summary": summarize(description),
                "tech_stack": container.get("tech_stack", []),
                "type": container.get("type"),
                "status": container.get("status", "active"),
                "icon": slug,
                "icon_url": f"/static/icons/{slug}.svg",
            }
        )
    return tiles


def overview() -> dict:
    system = load_arch()
    containers = system.get("containers", [])
    components = sum(len(c.get("components", []) or []) for c in containers)
    rels = system.get("relationships", [])
    statuses: dict[str, int] = {}
    for c in containers:
        statuses[c.get("status", "active")] = statuses.get(c.get("status", "active"), 0) + 1
    return {
        "name": system["name"],
        "description": system.get("description", "").strip(),
        "owner": system.get("owner"),
        "standards": system.get("standards", []),
        "containers": len(containers),
        "components": components,
        "relationships": len(rels),
        "statuses": statuses,
        "links": LINKS,
    }


def config_registry() -> dict:
    system = load_arch()
    services = load_compose()
    meta = {c["id"]: c for c in system.get("containers", [])}
    arch_ids = compose_arch_ids()
    out = []
    for name, svc in services.items():
        env = redact_env_keys(sorted((svc.get("environment") or {}).keys()))
        out.append({
            "service": name,
            "image": svc.get("image"),
            "profiles": svc.get("profiles", ["default"]),
            "ports": [str(p) for p in svc.get("ports", [])],
            **env,  # keys only; secret names replaced
            "depends_on": sorted((svc.get("depends_on") or {}).keys()),
            "volumes": [str(v).split(":")[0] for v in svc.get("volumes", [])],
            "sidecar": {
                k: meta[arch_ids[name]].get(k)
                for k in ("name", "status", "tech_stack")
                if arch_ids.get(name) in meta
            } or None,
        })
    return {"services": out, "versions": parse_versions()}


def tile_html(tile: dict) -> str:
    tech = " · ".join(tile["tech_stack"]) or "Platform component"
    planned = tile["status"] != "active"
    badge = '<span class="badge">planned</span>' if planned else ""
    return f"""
<button class="tile{' is-planned' if planned else ''}" type="button" aria-pressed="false"
        aria-label="{escape(tile['name'])} — show technology and role" title="{escape(tile['description'])}"
        data-tile="{escape(tile['id'])}">
  <span class="tile-inner">
    <span class="tile-face tile-front">
      {badge}
      <span class="icon-wrap"><img class="tech-icon" src="{escape(tile['icon_url'])}" alt="" width="42" height="42" loading="lazy"></span>
      <span class="tile-name">{escape(tile['name'])}</span>
      <span class="tile-tech">{escape(tech)}</span>
      <span class="tile-hint">Click to flip</span>
    </span>
    <span class="tile-face tile-back">
      <span class="eyebrow">Technology</span>
      <span class="back-tech">{escape(tech)}</span>
      <span class="eyebrow">Role in the stack</span>
      <span class="tile-role">{escape(tile['summary'])}</span>
    </span>
  </span>
</button>"""


STYLE = """
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { font-family: ui-sans-serif, system-ui, -apple-system, sans-serif; margin: 0; background: #0f172a; color: #e2e8f0; }
main { max-width: 1180px; margin: 0 auto; padding: 40px 24px 56px; }
h1 { margin: 0 0 4px; font-size: 28px; }
h2 { font-size: 18px; margin: 36px 0 4px; }
.about { max-width: 80ch; margin: 0 0 8px; }
.about p { line-height: 1.7; color: #cbd5e1; font-size: 15px; margin: 0 0 10px; }
.stats { display: flex; flex-wrap: wrap; gap: 24px; color: #94a3b8; margin: 16px 0 8px; }
.stats div { min-width: 84px; }
.stats b { color: #f8fafc; font-size: 20px; display: block; line-height: 1.1; }
.stats span { display: block; font-size: 11px; text-transform: uppercase; letter-spacing: .07em; margin-top: 3px; }
.tag { font-size: 12px; color: #94a3b8; margin: 4px 0 18px; }
a.plain { color: #38bdf8; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 12px; margin: 18px 0 8px; }
.card { display: block; background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px 16px; color: #e2e8f0; text-decoration: none; }
.card:hover { border-color: #38bdf8; }
.card span { display: block; color: #94a3b8; font-size: 12px; margin-top: 4px; overflow-wrap: anywhere; }
.gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; margin: 18px 0 8px; }
.tile { height: 260px; padding: 0; border: 0; background: none; perspective: 1200px; cursor: pointer; font: inherit; color: inherit; text-align: left; }
.tile-inner { position: relative; display: block; width: 100%; height: 100%; transform-style: preserve-3d; transition: transform .65s cubic-bezier(.2, .75, .25, 1); }
.tile[aria-pressed="true"] .tile-inner { transform: rotateY(180deg); }
.tile-face { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: flex-start; gap: 6px; padding: 18px; border: 1px solid #334155; border-radius: 16px; background: linear-gradient(150deg, #1e293b 0%, #162033 100%); backface-visibility: hidden; -webkit-backface-visibility: hidden; box-shadow: 0 8px 24px rgba(2, 6, 23, .35); }
.tile:hover .tile-face { border-color: #38bdf8; }
.tile:focus-visible { outline: none; }
.tile:focus-visible .tile-face { box-shadow: 0 0 0 2px #0f172a, 0 0 0 4px #38bdf8; }
.tile-front { justify-content: center; }
.tile-front .tile-hint { position: absolute; left: 18px; bottom: 14px; margin-top: 0; }
.tile-back { transform: rotateY(180deg); overflow-y: auto; }
.icon-wrap { display: grid; place-items: center; width: 60px; height: 60px; border-radius: 15px; background: #e2e8f0; margin-bottom: 6px; flex: none; }
.tech-icon { width: 42px; height: 42px; object-fit: contain; }
.tile-name { font-size: 16px; font-weight: 650; line-height: 1.25; }
.tile-tech { font-size: 12px; color: #7dd3fc; line-height: 1.4; }
.tile-hint { margin-top: auto; font-size: 10px; color: #64748b; letter-spacing: .06em; text-transform: uppercase; }
.eyebrow { font-size: 10px; text-transform: uppercase; letter-spacing: .1em; color: #94a3b8; margin-top: 6px; }
.back-tech { font-size: 13px; color: #7dd3fc; line-height: 1.4; }
.tile-role { font-size: 11.5px; line-height: 1.55; color: #cbd5e1; overflow-wrap: anywhere; }
.badge { position: absolute; top: 12px; right: 12px; font-size: 10px; text-transform: uppercase; letter-spacing: .08em; color: #fbbf24; border: 1px solid #78350f; background: #451a03; padding: 2px 6px; border-radius: 999px; }
.is-planned .tile-face { border-style: dashed; }
.is-planned .icon-wrap { opacity: .8; }
@media (prefers-reduced-motion: reduce) { .tile-inner { transition: none; } }
@media (max-width: 600px) { main { padding: 24px 16px 40px; } .tile { height: 280px; } }
"""

SCRIPT = """
document.querySelectorAll('.tile').forEach(function (tile) {
  tile.addEventListener('click', function () {
    var flipped = tile.getAttribute('aria-pressed') === 'true';
    tile.setAttribute('aria-pressed', String(!flipped));
  });
});
"""


@app.get("/api/overview")
def api_overview() -> dict:
    return overview()


@app.get("/api/gallery")
def api_gallery() -> dict:
    return {"tiles": gallery()}


@app.get("/api/config")
def api_config() -> dict:
    return config_registry()


@app.get("/api/versions")
def api_versions() -> dict:
    return {"versions": parse_versions()}


@app.get("/", response_class=HTMLResponse)
def landing() -> str:
    o = overview()
    tiles = gallery()
    cards = "\n".join(
        f'<a class="card" href="{escape(url)}" target="_blank" rel="noopener">{escape(label)}<span>{escape(url)}</span></a>'
        for label, url in o["links"].items()
    )
    tiles_html = "\n".join(tile_html(t) for t in tiles)
    desc = " ".join(o["description"].split())
    sentences = re.split(r"(?<=[.!?])\s+", desc)
    paragraphs = [
        " ".join(sentences[i:i + 2]) for i in range(0, len(sentences), 2)
    ]
    about = "\n".join(f"<p>{escape(x)}</p>" for x in paragraphs)
    standards = ", ".join(escape(s) for s in o["standards"])
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(o['name'])}</title>
<style>{STYLE}</style></head><body><main>
<h1>{escape(o['name'])}</h1><div class="about">{about}</div>
<div class="stats">
<div><b>{o['containers']}</b><span>containers</span></div><div><b>{o['components']}</b><span>components</span></div>
<div><b>{o['relationships']}</b><span>relationships</span></div><div><b>{len(o['standards'])}</b><span>standards</span></div>
</div>
<p class="tag">Standards: {standards} · <a class="plain" href="/api/config">Configuration registry (JSON)</a> · <a class="plain" href="/api/gallery">Gallery (JSON)</a> · <a class="plain" href="/api/overview">Overview (JSON)</a></p>
<h2>Component gallery</h2>
<p class="tag">One tile per platform container. Click a tile (or focus it and press Enter) to spin it and read the technology and its role in the stack.</p>
<div class="gallery">{tiles_html}</div>
<h2>Jump to</h2>
<div class="grid">{cards}</div>
<script>{SCRIPT}</script>
</main></body></html>"""


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8005)
