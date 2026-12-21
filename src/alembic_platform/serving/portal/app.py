"""Platform Portal (CNT-PORTAL).

Unified landing page and read-only configuration registry:
  * GET /               system overview, component gallery (flip tiles) and
                        navigation cards
  * GET /api/overview   JSON overview (counts, statuses, links)
  * GET /api/gallery    JSON gallery tiles (name, technology, icon, role)
  * GET /api/config     per-container compose config (env KEYS only, values
                        redacted), sidecar metadata and the version matrix
  * GET /api/versions   parsed version matrix
  * GET /git            read-only Forgejo repositories + Woodpecker pipelines UI
  * GET /api/git        JSON Git/CI overview (tokens never returned)
  * GET /static/icons/  vendored technology icons used by the gallery
  * /api/control/*      Dex-authenticated control plane actions: trigger
                        allow-listed Dagster jobs, start/inspect chaos drills and
                        start/stop/restart compose services through the chaos API

Loopback-only. Control plane changes require a Dex bearer token with the
operator role (`svc-platform` in phase 1); read-only status is available to
viewer clients. See DEC-DP-018/020 and docs/evidence/control-plane.md.

ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL"
ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-OVERVIEW"
ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-GALLERY"
ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONFIG"
ArchID = "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONTROL"
@arch-rel: REL-PORTAL-TELEMETRY-01
"""
from __future__ import annotations

import os
import re
import time
from html import escape
from pathlib import Path
from typing import Any

import requests
import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from alembic_platform.core.authz import AuthError, Principal, authenticate_header, require_role
from alembic_platform.core.telemetry import emit_audit, install_fastapi

ARCH = Path(os.environ.get("ARCH_FILE", "/config/system.arch.yaml"))
COMPOSE = Path(os.environ.get("COMPOSE_FILE", "/config/docker-compose.yml"))
VERSIONS = Path(os.environ.get("VERSIONS_FILE", "/config/versions.md"))
STATIC = Path(__file__).resolve().parent / "static"
DAGSTER_GRAPHQL_URL = os.environ.get("DAGSTER_GRAPHQL_URL", "http://dagster:3000/graphql")
DAGSTER_REPOSITORY_LOCATION = os.environ.get("DAGSTER_REPOSITORY_LOCATION", "definitions.py")
DAGSTER_REPOSITORY_NAME = os.environ.get("DAGSTER_REPOSITORY_NAME", "__repository__")
CHAOS_API_URL = os.environ.get("CHAOS_API_URL", "http://chaos-api:8010").rstrip("/")
CONTROL_JOBS = tuple(
    item.strip()
    for item in os.environ.get(
        "CONTROL_JOBS",
        "smoke_job,export_job,reconcile_job,maintenance_job,ontology_rebuild_job,daily_platform",
    ).split(",")
    if item.strip()
)
CONTROL_DRILLS = ("uc", "kafka", "lakehouse", "spark-connect", "dagster")
CONTROL_SERVICE_ACTIONS = ("start", "stop", "restart")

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
    "Control plane API docs": os.environ.get(
        "CONTROL_DOCS_URL", "http://127.0.0.1:8005/docs"
    ),
    "OpenLineage lineage UI": os.environ.get(
        "OPENLINEAGE_URL", "http://127.0.0.1:13003"
    ),
    "Supabase Studio": os.environ.get("SUPABASE_URL", "http://127.0.0.1:54321"),
    "BaaS web app": os.environ.get("SUPABASE_APP_URL", "http://127.0.0.1:13005"),
    "Forgejo repositories": os.environ.get(
        "FORGEJO_PUBLIC_URL", "http://forgejo.localhost:13030"
    ),
    "Woodpecker pipelines": os.environ.get(
        "WOODPECKER_PUBLIC_URL", "http://127.0.0.1:13032"
    ),
}

FORGEJO_URL = os.environ.get("FORGEJO_URL", "http://forgejo:3000").rstrip("/")
FORGEJO_PUBLIC_URL = os.environ.get(
    "FORGEJO_PUBLIC_URL", "http://forgejo.localhost:13030"
).rstrip("/")
FORGEJO_TOKEN = os.environ.get("GIT_FORGEJO_TOKEN") or os.environ.get(
    "FORGEJO_TOKEN", ""
)
FORGEJO_ADMIN_USER = os.environ.get("FORGEJO_ADMIN_USER", "gitci-admin")
FORGEJO_ADMIN_PASSWORD = os.environ.get("FORGEJO_ADMIN_PASSWORD", "")
WOODPECKER_URL = os.environ.get(
    "WOODPECKER_URL", "http://woodpecker-server:8000"
).rstrip("/")
WOODPECKER_PUBLIC_URL = os.environ.get(
    "WOODPECKER_PUBLIC_URL", "http://127.0.0.1:13032"
).rstrip("/")
WOODPECKER_TOKEN_FILE = Path(
    os.environ.get("WOODPECKER_TOKEN_FILE", "/config/gitci/woodpecker.env")
)

# One icon per container. Unknown technologies fall through to keyword rules
# and finally to the platform glyph, so a new container never renders broken.
ICON_BY_ID = {
    "SYS-DATA-PLATFORM.CNT-LAKEHOUSE": "iceberg",
    "SYS-DATA-PLATFORM.CNT-KAFKA": "apachekafka",
    "SYS-DATA-PLATFORM.CNT-UC": "unitycatalog",
    "SYS-DATA-PLATFORM.CNT-SPARK": "apachespark",
    "SYS-DATA-PLATFORM.CNT-KYUUBI": "kyuubi",
    "SYS-DATA-PLATFORM.CNT-FLINK": "apacheflink",
    "SYS-DATA-PLATFORM.CNT-TRINO": "trino",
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
    "SYS-DATA-PLATFORM.CNT-PORTAINER": "portainer",
    "SYS-DATA-PLATFORM.CNT-IDP": "openid",
    "SYS-DATA-PLATFORM.CNT-KEYVAULT": "keyvault",
    "SYS-DATA-PLATFORM.CNT-SOURCECONTROL": "forgejo",
    "SYS-DATA-PLATFORM.CNT-CICD": "woodpecker",
    "SYS-DATA-PLATFORM.CNT-DEPLOYMENT": "deployment",
    "SYS-DATA-PLATFORM.CNT-LINEAGE": "openlineage",
    "SYS-DATA-PLATFORM.CNT-SUPABASE": "supabase",
    "SYS-DATA-PLATFORM.CNT-WEBAPP": "webapp",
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
    ("supabase", "supabase"),
    ("marquez", "openlineage"),
    ("openlineage", "openlineage"),
    ("python", "python"),
    ("trino", "trino"),
    ("portainer", "portainer"),
    ("keyvault", "keyvault"),
    ("+forgejo", "forgejo"),
    ("woodpecker", "woodpecker"),
    ("deployment", "deployment"),
)

PLATFORM_LOGO_SLUG = "alembic-logo"
PLATFORM_LOGO_URL = "/static/alembic-logo.png"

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
    r"(PASSWORD|SECRET|TOKEN|CREDENTIAL|ACCESS_KEY|PRIVATE_KEY|"
    r"ANON_KEY|SERVICE_ROLE_KEY|SERVICE_KEY|API_KEY|CRYPTO_KEY|ENC_KEY)",
    re.IGNORECASE,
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
    """Resolve a technology-specific icon slug, with the platform logo fallback."""
    slug = ICON_BY_ID.get(container.get("id", ""))
    if not slug:
        blob = " ".join(
            [container.get("name", ""), *container.get("tech_stack", [])]
        ).lower()
        slug = next((candidate for needle, candidate in ICON_RULES if needle in blob), None)
    if slug and (STATIC / "icons" / f"{slug}.svg").is_file():
        return slug
    return PLATFORM_LOGO_SLUG


def icon_url_for(slug: str) -> str:
    """Return the served URL for a resolved icon slug."""
    if slug == PLATFORM_LOGO_SLUG:
        return PLATFORM_LOGO_URL
    return f"/static/icons/{slug}.svg"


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
                "icon_url": icon_url_for(slug),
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


def _gitci_get_json(
    url: str, *, headers: dict[str, str], auth: tuple[str, str] | None = None
) -> tuple[Any, str | None]:
    try:
        response = requests.get(
            url, headers=headers, auth=auth, timeout=4
        )
    except requests.RequestException as exc:
        return None, f"unavailable ({exc.__class__.__name__})"
    if response.status_code != 200:
        return None, f"HTTP {response.status_code}"
    try:
        return response.json(), None
    except ValueError:
        return None, "invalid JSON response"


def _woodpecker_token() -> str:
    token = os.environ.get("WOODPECKER_TOKEN", "").strip()
    if token:
        return token
    try:
        text = WOODPECKER_TOKEN_FILE.read_text(encoding="utf-8")
    except OSError:
        return ""
    for line in text.splitlines():
        if line.startswith("WOODPECKER_TOKEN="):
            return line.split("=", 1)[1].strip()
    return ""


def _forgejo_status() -> dict:
    base = {"url": FORGEJO_PUBLIC_URL, "reachable": False, "repositories": [], "error": None}
    headers = {"Accept": "application/json"}
    auth: tuple[str, str] | None = None
    if FORGEJO_TOKEN:
        headers["Authorization"] = f"Bearer {FORGEJO_TOKEN}"
    elif FORGEJO_ADMIN_USER and FORGEJO_ADMIN_PASSWORD:
        auth = (FORGEJO_ADMIN_USER, FORGEJO_ADMIN_PASSWORD)
    else:
        base["error"] = "Forgejo credentials not configured"
        return base
    payload, error = _gitci_get_json(
        f"{FORGEJO_URL}/api/v1/repos/search?limit=50&sort=updated&order=desc",
        headers=headers,
        auth=auth,
    )
    if error:
        base["error"] = f"Forgejo {error}"
        return base
    records = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(records, list):
        base["error"] = "Forgejo returned invalid repository data"
        return base
    repositories = []
    for item in records:
        if not isinstance(item, dict):
            continue
        full_name = str(item.get("full_name") or "")
        if not full_name:
            continue
        repositories.append(
            {
                "fullName": full_name,
                "defaultBranch": item.get("default_branch"),
                "private": bool(item.get("private")),
                "updatedAt": item.get("updated_at"),
                "url": f"{FORGEJO_PUBLIC_URL}/{full_name}",
            }
        )
    return {**base, "reachable": True, "repositories": repositories}


def _woodpecker_status() -> dict:
    base = {
        "url": WOODPECKER_PUBLIC_URL,
        "reachable": False,
        "repositories": [],
        "pipelines": [],
        "error": None,
    }
    token = _woodpecker_token()
    if not token:
        base["error"] = "Woodpecker API token not configured"
        return base
    headers = {"Accept": "application/json", "Authorization": f"Bearer {token}"}
    payload, error = _gitci_get_json(
        f"{WOODPECKER_URL}/api/user/repos?all=true", headers=headers
    )
    if error:
        base["error"] = f"Woodpecker {error}"
        return base
    if not isinstance(payload, list):
        base["error"] = "Woodpecker returned invalid repository data"
        return base
    repositories = []
    for item in payload:
        if not isinstance(item, dict) or item.get("id") is None:
            continue
        repo_id = int(item["id"])
        full_name = str(item.get("full_name") or item.get("name") or f"repo-{repo_id}")
        repositories.append(
            {
                "id": repo_id,
                "fullName": full_name,
                "active": bool(item.get("active")),
                "url": f"{WOODPECKER_PUBLIC_URL}/repos/{repo_id}",
            }
        )
    pipelines = []
    for repository in repositories[:20]:
        repo_id = repository["id"]
        runs, _ = _gitci_get_json(
            f"{WOODPECKER_URL}/api/repos/{repo_id}/pipelines?perPage=5",
            headers=headers,
        )
        if not isinstance(runs, list):
            continue
        for run in runs:
            if not isinstance(run, dict):
                continue
            number = run.get("number")
            if number is None:
                continue
            pipelines.append(
                {
                    "repo": repository["fullName"],
                    "number": number,
                    "status": str(run.get("status") or "unknown"),
                    "branch": run.get("branch"),
                    "commit": run.get("commit"),
                    "event": run.get("event"),
                    "created": run.get("created"),
                    "url": f"{WOODPECKER_PUBLIC_URL}/repos/{repo_id}/pipeline/{number}",
                }
            )
    pipelines.sort(
        key=lambda item: (str(item.get("created") or ""), int(item["number"])),
        reverse=True,
    )
    return {
        **base,
        "reachable": True,
        "repositories": repositories,
        "pipelines": pipelines[:50],
    }


def gitci_status() -> dict:
    return {
        "forgejo": _forgejo_status(),
        "woodpecker": _woodpecker_status(),
        "links": {
            "forgejo": FORGEJO_PUBLIC_URL,
            "woodpecker": WOODPECKER_PUBLIC_URL,
        },
    }


def _repo_rows(repositories: list[dict], *, kind: str) -> str:
    if not repositories:
        return f'<tr><td colspan="4">No {escape(kind)} repositories found.</td></tr>'
    rows = []
    for repo in repositories:
        name = escape(str(repo.get("fullName") or repo.get("name") or ""))
        url = escape(str(repo.get("url") or ""))
        meta = (
            f"private={repo.get('private')} · branch={repo.get('defaultBranch')}"
            if kind == "Forgejo"
            else f"active={repo.get('active')}"
        )
        updated = str(repo.get("updatedAt") or "—")
        rows.append(
            f'<tr><td><a href="{url}" target="_blank" rel="noopener">{name}</a></td>'
            f"<td>{escape(meta)}</td><td>{escape(updated)}</td>"
            f'<td><a href="{url}" target="_blank" rel="noopener">Open</a></td></tr>'
        )
    return "\n".join(rows)


def _pipeline_rows(pipelines: list[dict]) -> str:
    if not pipelines:
        return '<tr><td colspan="6">No CI pipelines found.</td></tr>'
    rows = []
    for item in pipelines:
        url = escape(str(item.get("url") or ""))
        commit = str(item.get("commit") or "")
        number = escape(str(item.get("number")))
        repo = escape(str(item.get("repo") or ""))
        status = escape(str(item.get("status") or ""))
        branch = escape(str(item.get("branch") or "—"))
        event = escape(str(item.get("event") or "—"))
        rows.append(
            "<tr>"
            f'<td><a href="{url}" target="_blank" rel="noopener">#{number}</a></td>'
            f"<td>{repo}</td><td>{status}</td><td>{branch}</td>"
            f"<td><code>{escape(commit[:12])}</code></td><td>{event}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def git_page() -> str:
    status = gitci_status()
    try:
        system_name = str(overview()["name"])
    except Exception:  # noqa: BLE001 - page remains usable without sidecar file
        system_name = "Alembic"
    forgejo = status["forgejo"]
    woodpecker = status["woodpecker"]
    forgejo_note = (
        f"<p class='tag'>Forgejo API: {escape(str(forgejo['error']))}</p>"
        if forgejo.get("error")
        else "<p class='tag'>Forgejo API reachable.</p>"
    )
    woodpecker_note = (
        f"<p class='tag'>Woodpecker API: {escape(str(woodpecker['error']))}</p>"
        if woodpecker.get("error")
        else "<p class='tag'>Woodpecker API reachable.</p>"
    )
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Git and CI overview · {escape(system_name)}</title>
<link rel="icon" type="image/png" href="{PLATFORM_LOGO_URL}">
<style>{STYLE}
table.data {{ width: 100%; border-collapse: collapse; margin: 8px 0 22px; font-size: 13px; }}
table.data th, table.data td {{ text-align: left; border-bottom: 1px solid #334155; padding: 7px 8px; vertical-align: top; }}
table.data a {{ color: #38bdf8; }}
code {{ color: #7dd3fc; }}
</style></head><body><main>
<p class="tag"><a class="plain" href="/">← Platform Portal</a> · <a class="plain" href="/api/git">Git/CI JSON</a></p>
<h1>Git and CI overview</h1>
<p class="about">Read-only view of local Forgejo repositories and Woodpecker CI repositories and recent pipelines. Use the native UIs for editing, merges and pipeline logs.</p>
<p class="tag">Native UIs: <a class="plain" href="{escape(FORGEJO_PUBLIC_URL)}" target="_blank" rel="noopener">Forgejo repositories</a> · <a class="plain" href="{escape(WOODPECKER_PUBLIC_URL)}" target="_blank" rel="noopener">Woodpecker CI pipelines</a></p>
<h2>Forgejo repositories</h2>
{forgejo_note}
<table class="data" aria-label="Forgejo repositories">
<thead><tr><th>Repository</th><th>Metadata</th><th>Updated</th><th>Open</th></tr></thead>
<tbody>{_repo_rows(forgejo.get('repositories', []), kind='Forgejo')}</tbody>
</table>
<h2>Woodpecker repositories</h2>
{woodpecker_note}
<table class="data" aria-label="Woodpecker repositories">
<thead><tr><th>Repository</th><th>Metadata</th><th>Updated</th><th>Open</th></tr></thead>
<tbody>{_repo_rows(woodpecker.get('repositories', []), kind='Woodpecker')}</tbody>
</table>
<h2>Recent CI pipelines</h2>
<table class="data" aria-label="Woodpecker pipelines">
<thead><tr><th>Pipeline</th><th>Repository</th><th>Status</th><th>Branch</th><th>Commit</th><th>Event</th></tr></thead>
<tbody>{_pipeline_rows(woodpecker.get('pipelines', []))}</tbody>
</table>
</main></body></html>"""


DAGSTER_STATUS_QUERY = """
query ControlStatus {
  repositoriesOrError {
    __typename
    ... on RepositoryConnection {
      nodes {
        name
        location { name }
        jobs { name }
        schedules { name cronSchedule executionTimezone }
      }
    }
    ... on PythonError { message }
  }
}
"""

DAGSTER_LAUNCH_MUTATION = """
mutation LaunchRun($executionParams: ExecutionParams!) {
  launchRun(executionParams: $executionParams) {
    __typename
    ... on LaunchRunSuccess { run { runId status } }
    ... on PythonError { message }
    ... on PipelineNotFoundError { message }
    ... on InvalidSubsetError { message }
  }
}
"""


def _control_principal(request: Request) -> Principal:
    try:
        return authenticate_header(request.headers.get("authorization"))
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


def _control_operator(request: Request) -> Principal:
    principal = _control_principal(request)
    try:
        require_role(principal, "operator")
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return principal


def _dagster_graphql(query: str, variables: dict | None = None) -> dict:
    try:
        response = requests.post(
            DAGSTER_GRAPHQL_URL,
            json={"query": query, "variables": variables or {}},
            timeout=5,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError(f"Dagster GraphQL unavailable: {exc}") from exc
    if payload.get("errors"):
        messages = "; ".join(str(err.get("message", err)) for err in payload["errors"])
        raise RuntimeError(f"Dagster GraphQL errors: {messages}")
    return payload.get("data") or {}


def _control_orchestrator_status() -> dict:
    try:
        data = _dagster_graphql(DAGSTER_STATUS_QUERY)
    except RuntimeError as exc:
        return {"reachable": False, "error": str(exc)}
    repositories = data.get("repositoriesOrError", {})
    if repositories.get("__typename") != "RepositoryConnection":
        return {"reachable": False, "error": repositories.get("message", "repository unavailable")}
    nodes = repositories.get("nodes", []) or []
    jobs = sorted({job["name"] for node in nodes for job in node.get("jobs", [])})
    schedules = [
        {
            "name": schedule["name"],
            "cron": schedule.get("cronSchedule"),
            "timezone": schedule.get("executionTimezone"),
        }
        for node in nodes
        for schedule in node.get("schedules", [])
    ]
    return {"reachable": True, "jobs": jobs, "schedules": schedules}


def _chaos_status(principal: Principal) -> dict:
    try:
        response = requests.get(
            f"{CHAOS_API_URL}/drills",
            headers={"Authorization": f"Bearer {principal.token}"},
            timeout=3,
        )
        if response.status_code != 200:
            return {"reachable": False, "status": response.status_code}
        body = response.json()
    except (requests.RequestException, ValueError) as exc:
        return {"reachable": False, "error": str(exc)}
    return {"reachable": True, "drills": body.get("drills", []), "runs": body.get("runs", [])}


def _chaos_call(
    method: str, path: str, principal: Principal, *, status_code: int = 200
) -> tuple[dict, int]:
    try:
        response = requests.request(
            method,
            f"{CHAOS_API_URL}{path}",
            headers={"Authorization": f"Bearer {principal.token}"},
            timeout=15,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"chaos API unavailable: {exc}") from exc
    try:
        body: Any = response.json()
    except ValueError:
        body = {"detail": response.text[:500]}
    if response.status_code not in (200, 202):
        detail = body.get("detail") if isinstance(body, dict) else body
        raise HTTPException(status_code=response.status_code, detail=detail)
    return body, status_code


def _launch_orchestrator_job(job_name: str, principal: Principal) -> dict:
    variables = {
        "executionParams": {
            "selector": {
                "repositoryLocationName": DAGSTER_REPOSITORY_LOCATION,
                "repositoryName": DAGSTER_REPOSITORY_NAME,
                "jobName": job_name,
            },
            "runConfigData": {},
        }
    }
    try:
        data = _dagster_graphql(DAGSTER_LAUNCH_MUTATION, variables)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    result = data.get("launchRun")
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="orchestrator returned no launch result")
    if result.get("__typename") != "LaunchRunSuccess":
        raise HTTPException(
            status_code=502,
            detail=result.get("message") or f"orchestrator rejected run ({result.get('__typename')})",
        )
    run = result.get("run") or {}
    emit_audit(
        "portal",
        "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONTROL",
        "control job launch",
        attributes={
            "actor": principal.audience or principal.subject,
            "job": job_name,
            "run_id": run.get("runId", ""),
        },
    )
    return {
        "job": job_name,
        "run_id": run.get("runId"),
        "status": run.get("status"),
        "launched_by": principal.audience or principal.subject,
    }


def _proxy_chaos_post(
    path: str, principal: Principal, *, action: str, target: str
) -> dict:
    body, _ = _chaos_call("POST", path, principal, status_code=202)
    emit_audit(
        "portal",
        "SYS-DATA-PLATFORM.CNT-PORTAL.CMP-CONTROL",
        action,
        attributes={
            "actor": principal.audience or principal.subject,
            "target": target,
            "run_id": body.get("id", "") if isinstance(body, dict) else "",
        },
    )
    return body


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
h1 { margin: 0 0 4px; font-size: 28px; display: flex; align-items: center; gap: 12px; }
.brand-logo { width: 40px; height: 40px; object-fit: contain; flex: none; }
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


@app.get("/api/control/status")
def api_control_status(request: Request) -> dict:
    principal = _control_principal(request)
    return {
        "principal": {
            "subject": principal.subject,
            "audience": principal.audience,
            "role": principal.role,
        },
        "jobs": list(CONTROL_JOBS),
        "drills": list(CONTROL_DRILLS),
        "service_actions": list(CONTROL_SERVICE_ACTIONS),
        "orchestrator": _control_orchestrator_status(),
        "chaos_api": _chaos_status(principal),
    }


@app.post("/api/control/jobs/{job_name}", status_code=202)
def api_control_job(job_name: str, request: Request) -> dict:
    principal = _control_operator(request)
    if job_name not in CONTROL_JOBS:
        raise HTTPException(status_code=404, detail=f"job is not allow-listed: {job_name}")
    return _launch_orchestrator_job(job_name, principal)


@app.get("/api/control/drills")
def api_control_drills(request: Request) -> dict:
    principal = _control_principal(request)
    body, _ = _chaos_call("GET", "/drills", principal)
    return body


@app.post("/api/control/drills/{drill}", status_code=202)
def api_control_drill(drill: str, request: Request) -> dict:
    principal = _control_operator(request)
    if drill not in CONTROL_DRILLS:
        raise HTTPException(status_code=404, detail=f"unknown drill: {drill}")
    return _proxy_chaos_post(
        f"/drills/{drill}", principal, action="control drill start", target=drill
    )


@app.get("/api/control/drills/runs/{run_id}")
def api_control_drill_run(run_id: str, request: Request) -> dict:
    principal = _control_principal(request)
    body, _ = _chaos_call("GET", f"/drills/runs/{run_id}", principal)
    return body


@app.get("/api/control/services")
def api_control_services(request: Request) -> dict:
    principal = _control_principal(request)
    body, _ = _chaos_call("GET", "/services", principal)
    return body


@app.post("/api/control/services/{service}/{action}")
def api_control_service(service: str, action: str, request: Request) -> dict:
    principal = _control_operator(request)
    if action not in CONTROL_SERVICE_ACTIONS:
        raise HTTPException(status_code=400, detail=f"unsupported action: {action}")
    return _proxy_chaos_post(
        f"/services/{service}/{action}",
        principal,
        action="control service action",
        target=f"{service}:{action}",
    )


@app.get("/api/git")
def api_git() -> dict:
    return gitci_status()


@app.get("/git", response_class=HTMLResponse)
def git_ui() -> str:
    return git_page()


@app.get("/", response_class=HTMLResponse)
def landing() -> str:
    o = overview()
    tiles = gallery()
    cards = '<a class="card" href="/git">Git and CI overview<span>Forgejo repositories and Woodpecker pipelines (read-only)</span></a>\n' + "\n".join(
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
<link rel="icon" type="image/png" href="{PLATFORM_LOGO_URL}">
<style>{STYLE}</style></head><body><main>
<h1><img class="brand-logo" src="{PLATFORM_LOGO_URL}" alt="Alembic logo" width="40" height="40">{escape(o['name'])}</h1><div class="about">{about}</div>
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
