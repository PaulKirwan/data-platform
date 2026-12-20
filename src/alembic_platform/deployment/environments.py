# @arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-ENVROUTER
"""Environment registry, target routing and desired-state transformation.

# ArchID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-ENVROUTER"

Projects reference logical environments (``develop``, ``uat``,
``production``) only. This module resolves environment target settings and
secret-store credential references, then applies deterministic environment
prefixing to desired-state resources so the same project contract/config can be
promoted across environments without embedding endpoints or secrets.
"""
from __future__ import annotations

import copy
import json
import os
import re
from pathlib import Path
from typing import Any, Mapping

import yaml

from .engine.errors import ServiceUnavailableError, ValidationError

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG_PATH = ROOT / "config" / "deployment" / "deployment.yaml"
REQUIRED_ENVIRONMENTS = ("develop", "uat", "production")
SECRET_KEY_RE = re.compile(
    r"(password|secret|token|credential|api[_-]?key|private[_-]?key|authorization)",
    re.IGNORECASE,
)
ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$")


class EnvironmentConfigError(ValueError):
    """Raised when deployment environment configuration is invalid."""


def _contains_secret_like(value: Any) -> bool:
    if isinstance(value, Mapping):
        for key, item in value.items():
            if SECRET_KEY_RE.search(str(key)):
                return True
            if _contains_secret_like(item):
                return True
    elif isinstance(value, list):
        return any(_contains_secret_like(item) for item in value)
    elif isinstance(value, str) and value.lower().startswith("bearer "):
        return True
    return False


def reject_inline_secrets(value: Any, *, path: str = "desiredState") -> None:
    if _contains_secret_like(value):
        raise ValidationError(
            f"inline secrets are not allowed in {path}",
            details=[
                {
                    "path": path,
                    "message": "use environment names and secret-store references only",
                }
            ],
        )


def validate_environment_config(config: Any) -> dict[str, Any]:
    if not isinstance(config, Mapping):
        raise EnvironmentConfigError("deployment configuration must be an object")
    if str(config.get("version")) != "1.0":
        raise EnvironmentConfigError("unsupported deployment configuration version")
    environments = config.get("environments")
    if not isinstance(environments, Mapping):
        raise EnvironmentConfigError("environments must be an object")
    missing = [name for name in REQUIRED_ENVIRONMENTS if name not in environments]
    if missing:
        raise EnvironmentConfigError(
            "missing required environments: " + ", ".join(missing)
        )
    for name, env in environments.items():
        if not isinstance(env, Mapping):
            raise EnvironmentConfigError(f"environment {name!r} must be an object")
        for field in ("catalog", "schemaPrefix", "topicPrefix", "credentialsRef"):
            value = env.get(field)
            if not isinstance(value, str) or not value.strip():
                raise EnvironmentConfigError(
                    f"environment {name!r} is missing {field}"
                )
        if not str(env["credentialsRef"]).startswith("secret://"):
            raise EnvironmentConfigError(
                f"environment {name!r} credentialsRef must be a secret:// reference"
            )
    scopes = config.get("scopes", [])
    if not isinstance(scopes, list):
        raise EnvironmentConfigError("scopes must be an array")
    return dict(config)


def load_environment_config(path: str | Path | None = None) -> dict[str, Any]:
    config_path = Path(path) if path is not None else Path(
        os.environ.get("DEPLOYMENT_CONFIG", str(DEFAULT_CONFIG_PATH))
    )
    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise EnvironmentConfigError(
            f"deployment configuration unavailable at {config_path.name}"
        ) from exc
    except yaml.YAMLError as exc:
        raise EnvironmentConfigError(
            "deployment configuration is not valid YAML"
        ) from exc
    return validate_environment_config(raw)


class EnvironmentRouter:
    def __init__(
        self,
        *,
        config: Mapping[str, Any] | None = None,
        config_path: str | Path | None = None,
        secret_resolver: Any | None = None,
    ) -> None:
        self.config = validate_environment_config(
            config if config is not None else load_environment_config(config_path)
        )
        self.secret_resolver = secret_resolver

    def resolve(self, environment: str) -> dict[str, Any]:
        environments = self.config["environments"]
        if environment not in environments:
            raise ValidationError(
                f"unknown deployment environment {environment!r}",
                details=[
                    {
                        "path": "environment",
                        "message": f"environment must be one of {', '.join(sorted(environments))}",
                    }
                ],
            )
        resolved = copy.deepcopy(dict(environments[environment]))
        reference = resolved["credentialsRef"]
        if self.secret_resolver is None:
            raise ServiceUnavailableError(
                "deployment credential resolver is not configured",
                code="secret_unavailable",
            )
        try:
            raw = self.secret_resolver.resolve(reference)
        except ServiceUnavailableError:
            raise
        except Exception as exc:  # noqa: BLE001 - never expose resolver internals
            raise ServiceUnavailableError(
                "deployment credentials are unavailable",
                code="secret_unavailable",
            ) from exc
        try:
            credentials = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError as exc:
            raise ServiceUnavailableError(
                "deployment credentials are invalid",
                code="secret_unavailable",
            ) from exc
        if (
            not isinstance(credentials, Mapping)
            or not isinstance(credentials.get("clientId"), str)
            or not isinstance(credentials.get("clientSecret"), str)
        ):
            raise ServiceUnavailableError(
                "deployment credentials are incomplete",
                code="secret_unavailable",
            )
        resolved["credentials"] = {
            "clientId": credentials["clientId"],
            "clientSecret": credentials["clientSecret"],
        }
        return resolved


def _select_assets(desired_state: Mapping[str, Any], environment: str) -> tuple[list[Mapping[str, Any]], str | None]:
    spec = desired_state.get("spec")
    if isinstance(spec, Mapping) and isinstance(spec.get("workspaces"), list):
        workspaces = [item for item in spec["workspaces"] if isinstance(item, Mapping)]
        matches = [
            item
            for item in workspaces
            if item.get("environment") == environment or item.get("name") == environment
        ]
        selected = matches[0] if matches else (workspaces[0] if len(workspaces) == 1 else None)
        if selected is None:
            raise ValidationError(
                f"desired state has no workspace for environment {environment!r}"
            )
        assets = selected.get("assets")
        if not isinstance(assets, list):
            raise ValidationError("workspace assets must be an array")
        return assets, str(selected.get("name") or environment)
    assets = desired_state.get("assets")
    if not isinstance(assets, list):
        raise ValidationError("desiredState must contain assets or spec.workspaces")
    return assets, None


def transform_desired_state(
    environment: str,
    desired_state: Mapping[str, Any],
    resolved_env: Mapping[str, Any],
) -> dict[str, Any]:
    if not isinstance(desired_state, Mapping):
        raise ValidationError("desiredState must be an object")
    reject_inline_secrets(desired_state)
    raw_assets, workspace_name = _select_assets(desired_state, environment)
    if not raw_assets:
        raise ValidationError("desiredState must include at least one asset")
    catalog = str(resolved_env["catalog"])
    schema_prefix = str(resolved_env["schemaPrefix"])
    topic_prefix = str(resolved_env.get("topicPrefix") or f"{environment}.")
    service_principal = resolved_env.get("servicePrincipal")
    transformed: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for raw_asset in raw_assets:
        if not isinstance(raw_asset, Mapping):
            raise ValidationError("asset definitions must be objects")
        asset = copy.deepcopy(dict(raw_asset))
        original_id = asset.get("id")
        if not isinstance(original_id, str) or not ID_RE.fullmatch(original_id):
            raise ValidationError("asset id is required and must be a safe identifier")
        kind = asset.get("kind")
        if not isinstance(kind, str) or not kind:
            raise ValidationError(f"asset {original_id!r} is missing kind")
        env_asset_id = f"{environment}--{original_id}"
        if env_asset_id in seen_ids:
            raise ValidationError(f"duplicate asset id {original_id!r}")
        seen_ids.add(env_asset_id)
        asset["id"] = env_asset_id
        asset["sourceAssetId"] = original_id
        if isinstance(service_principal, str) and service_principal:
            asset["servicePrincipal"] = service_principal
        config = asset.get("configuration")
        if not isinstance(config, Mapping):
            config = {}
        config = copy.deepcopy(dict(config))
        if kind == "database":
            original_schema = config.get("schema")
            if not isinstance(original_schema, str) or not original_schema:
                raise ValidationError(
                    f"database asset {original_id!r} requires configuration.schema"
                )
            config["catalog"] = catalog
            if not original_schema.startswith(f"{schema_prefix}_"):
                config["schema"] = f"{schema_prefix}_{original_schema}"
        elif kind == "stream":
            topic = config.get("topic")
            if not isinstance(topic, str) or not topic:
                raise ValidationError(
                    f"stream asset {original_id!r} requires configuration.topic"
                )
            if not topic.startswith(topic_prefix):
                topic = f"{topic_prefix}{topic}"
            config["topic"] = topic
            subject = config.get("schemaSubject")
            if not isinstance(subject, str) or not subject:
                subject = f"{topic}-value"
            if not subject.startswith(topic_prefix):
                subject = f"{topic_prefix}{subject}"
            config["schemaSubject"] = subject
        elif kind == "logging":
            dataset = config.get("dataset")
            if not isinstance(dataset, str) or not dataset.startswith("platform."):
                raise ValidationError(
                    f"logging asset {original_id!r} requires configuration.dataset platform.<signal>"
                )
            signal = dataset[len("platform."):]
            prefix = f"{environment}-"
            if not signal.startswith(prefix):
                config["dataset"] = f"platform.{prefix}{signal}"
        elif kind == "report":
            name = asset.get("name")
            if isinstance(name, str) and name and not name.startswith(f"[{environment}] "):
                asset["name"] = f"[{environment}] {name}"
        asset["configuration"] = config
        transformed.append(asset)
    return {
        "environment": environment,
        "workspaceName": workspace_name,
        "assets": transformed,
    }
