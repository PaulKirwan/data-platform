#!/usr/bin/env python3
"""Generate a D4 v1.7 runtime snapshot from the data-platform inventory.

D4 ingests point-in-time observations; it does not collect runtime state.
This reference collector combines the declared sidecar with the actual Compose
service inventory (and, when Docker is available, the running compose
services) to produce a snapshot for ``d4 runtime validate``, ``d4 drift``,
``d4 assure --snapshot`` and ``d4 portfolio``.

Components are declared active CNT/CMP entities; a component is marked
``running`` when its container/component ArchID is backed by a running Compose
service, otherwise ``unknown`` (or all services are treated as present in
``--inventory compose`` CI mode). Non-person active relationships become the
observed dependency pairs. Technology is omitted because the declared
``tech_stack`` entries are heterogeneous and need a deployment collector
mapping before technology drift is meaningful.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

SERVICE_RE = re.compile(r"^  ([A-Za-z0-9_-]+):\s*$")
ARCH_ID_RE = re.compile(r'#\s*ArchID\s*=\s*"([^"]+)"')


def compose_inventory(path: Path) -> dict[str, list[str]]:
    """Map compose service -> ArchIDs from the service block comments."""
    service: str | None = None
    mapping: dict[str, list[str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = SERVICE_RE.match(line)
        if match:
            service = match.group(1)
            mapping.setdefault(service, [])
            continue
        if service:
            arch = ARCH_ID_RE.search(line)
            if arch:
                mapping[service].append(arch.group(1))
    return {name: ids for name, ids in mapping.items() if ids}


def running_services() -> set[str] | None:
    try:
        result = subprocess.run(
            ["docker", "ps", "--format", '{{.Label "com.docker.compose.service"}}'],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def collect(
    arch_path: Path,
    compose_path: Path,
    contracts_path: Path,
    environment: str,
    inventory: str,
    now: str | None,
) -> dict[str, Any]:
    model = yaml.safe_load(arch_path.read_text(encoding="utf-8"))["system"]
    containers = {
        item["id"]: item for item in model.get("containers", []) or []
    }
    active_nodes: dict[str, dict[str, Any]] = {}
    for container in model.get("containers", []) or []:
        if container.get("status", "active") == "active":
            active_nodes[container["id"]] = container
        for component in container.get("components", []) or []:
            if component.get("status", "active") == "active":
                active_nodes[component["id"]] = component

    mapping = compose_inventory(compose_path)
    if inventory == "compose":
        active_services = set(mapping)
    else:
        observed = running_services()
        if observed is None:
            active_services = set(mapping)
        else:
            active_services = observed
    running_ids: set[str] = set()
    for service, ids in mapping.items():
        if service in active_services:
            running_ids.update(ids)

    components = []
    for entity_id in sorted(active_nodes):
        entity = active_nodes[entity_id]
        parent = entity_id.rsplit(".", 1)[0] if ".CMP-" in entity_id else None
        is_running = entity_id in running_ids or (parent in running_ids)
        components.append(
            {
                "id": entity_id,
                "name": entity.get("name", entity_id),
                "status": "running" if is_running else "unknown",
                "instances": 1 if is_running else 0,
            }
        )

    pairs: dict[tuple[str, str], str] = {}
    for rel in model.get("relationships", []) or []:
        if rel.get("status", "active") != "active":
            continue
        source = rel.get("source", "")
        target = rel.get("target", "")
        if source.startswith("PER-") or target.startswith("PER-"):
            continue
        pair = (source, target)
        pairs.setdefault(pair, rel.get("protocol", ""))
    dependencies = [
        {
            "source": source,
            "target": target,
            **({"protocol": protocol} if protocol else {}),
        }
        for (source, target), protocol in sorted(pairs.items())
    ]

    contracts_data = yaml.safe_load(contracts_path.read_text(encoding="utf-8"))
    contracts = [
        {"id": item["id"], "version": str(item.get("version", ""))}
        for item in sorted(
            contracts_data.get("contracts", []), key=lambda x: x["id"]
        )
    ]

    collected_at = now or dt.datetime.now(dt.timezone.utc).replace(
        microsecond=0
    ).isoformat().replace("+00:00", "Z")
    mode = inventory if inventory != "auto" else (
        "docker" if running_services() is not None else "compose"
    )
    return {
        "runtime_version": "1.0",
        "system": model["id"],
        "environment": environment,
        "collected_at": collected_at,
        "source": {
            "tool": "scripts/d4/collect-runtime.py",
            "version": "1.0.0",
            "notes": (
                "Compose inventory and declared active non-person edges; "
                f"inventory mode={mode}. Technology omitted until a "
                "deployment collector maps images to declared tech_stack."
            ),
        },
        "components": components,
        "dependencies": dependencies,
        "contracts": contracts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arch", default="system.arch.yaml")
    parser.add_argument("--compose", default="compose/docker-compose.yml")
    parser.add_argument("--contracts", default="d4.contracts.yaml")
    parser.add_argument("--environment", default="reference")
    parser.add_argument("--inventory", choices=["auto", "docker", "compose"],
                        default="auto")
    parser.add_argument("--now", default="")
    parser.add_argument("--out", default="build/d4/runtime.yaml")
    args = parser.parse_args()
    snapshot = collect(
        Path(args.arch),
        Path(args.compose),
        Path(args.contracts),
        args.environment,
        args.inventory,
        args.now or None,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(yaml.safe_dump(snapshot, sort_keys=False), encoding="utf-8")
    print(
        f"RUNTIME-COLLECT-OK components={len(snapshot['components'])} "
        f"dependencies={len(snapshot['dependencies'])} "
        f"contracts={len(snapshot['contracts'])} out={out}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
