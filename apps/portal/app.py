"""Platform Portal (CNT-PORTAL).

Unified landing page and read-only configuration registry:
  * GET /            system overview from the D4 sidecar + navigation cards
  * GET /api/overview JSON overview (counts, statuses, links)
  * GET /api/config   per-container compose config (env KEYS only, values
                      redacted), sidecar metadata and the version matrix
  * GET /api/versions parsed version matrix

Loopback-only. The control plane (CMP-CONTROL) is designed but not enabled:
actions stay read-only until the IdP/RBAC phase (DEC-DP-018/020).

ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL"
ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW"
ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONFIG"
"""
from __future__ import annotations

import os
import re
from html import escape
from pathlib import Path

import yaml
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

ARCH = Path(os.environ.get("ARCH_FILE", "/config/system.arch.yaml"))
COMPOSE = Path(os.environ.get("COMPOSE_FILE", "/config/docker-compose.yml"))
VERSIONS = Path(os.environ.get("VERSIONS_FILE", "/config/versions.md"))

LINKS = {
    "Grafana dashboards": os.environ.get("GRAFANA_URL", "http://127.0.0.1:13000"),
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

app = FastAPI(title="Platform Portal")


def load_arch() -> dict:
    return yaml.safe_load(ARCH.read_text())["system"]


def load_compose() -> dict:
    return yaml.safe_load(COMPOSE.read_text()).get("services", {})


def compose_arch_ids() -> dict[str, str]:
    """Map compose service name -> container ArchID parsed from comments."""
    import re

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


@app.get("/api/overview")
def api_overview() -> dict:
    return overview()


@app.get("/api/config")
def api_config() -> dict:
    return config_registry()


@app.get("/api/versions")
def api_versions() -> dict:
    return {"versions": parse_versions()}


@app.get("/", response_class=HTMLResponse)
def landing() -> str:
    o = overview()
    cards = "\n".join(
        f'<a class="card" href="{escape(url)}" target="_blank" rel="noopener">{escape(label)}<span>{escape(url)}</span></a>'
        for label, url in o["links"].items()
    )
    containers = "\n".join(
        f"<tr><td>{escape(c['name'])}</td><td>{escape(c.get('status', 'active'))}</td>"
        f"<td>{escape(', '.join(c.get('tech_stack', [])))}</td></tr>"
        for c in load_arch().get("containers", [])
    )
    desc = " ".join(o["description"].split())
    sentences = re.split(r"(?<=[.!?])\s+", desc)
    paragraphs = [
        " ".join(sentences[i:i + 2]) for i in range(0, len(sentences), 2)
    ]
    about = "\n".join(f"<p>{escape(x)}</p>" for x in paragraphs)
    standards = ", ".join(escape(s) for s in o["standards"])
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{escape(o['name'])}</title>
<style>
body{{font-family:ui-sans-serif,system-ui,sans-serif;margin:0;background:#0f172a;color:#e2e8f0}}
main{{max-width:1100px;margin:0 auto;padding:40px 24px}}
h1{{margin:0 0 4px;font-size:28px}} p.sub{{color:#94a3b8;margin:0 0 24px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px;margin:24px 0}}
.card{{display:block;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:14px 16px;color:#e2e8f0;text-decoration:none}}
.card:hover{{border-color:#38bdf8}} .card span{{display:block;color:#94a3b8;font-size:12px;margin-top:4px}}
.about{{max-width:80ch;margin:0 0 8px}} .about p{{line-height:1.7;color:#cbd5e1;font-size:15px;margin:0 0 10px}}
.stats{{display:flex;gap:24px;color:#94a3b8;margin:16px 0 8px}} .stats b{{color:#f8fafc;font-size:20px;display:block}}
table{{width:100%;border-collapse:collapse;margin-top:8px;font-size:14px}}
td,th{{text-align:left;padding:6px 8px;border-bottom:1px solid #1e293b}} th{{color:#94a3b8;font-weight:500}}
.tag{{font-size:12px;color:#94a3b8}} a.plain{{color:#38bdf8}}
</style></head><body><main>
<h1>{escape(o['name'])}</h1><div class="about">{about}</div>
<div class="stats">
<div><b>{o['containers']}</b>containers</div><div><b>{o['components']}</b>components</div>
<div><b>{o['relationships']}</b>relationships</div><div><b>{len(o['standards'])}</b>standards</div>
</div>
<p class="tag">Standards: {standards} · <a class="plain" href="/api/config">Configuration registry (JSON)</a> · <a class="plain" href="/api/overview">Overview (JSON)</a></p>
<div class="grid">{cards}</div>
<h2 style="font-size:18px;margin-top:32px">Containers</h2>
<table><tr><th>Name</th><th>Status</th><th>Technology</th></tr>{containers}</table>
</main></body></html>"""
