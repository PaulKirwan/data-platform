"""Platform-hosted shared deployment engine runtime.

ArchID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT"
ArchID = "SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API"
@arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT
@arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-API
@arch-rel: REL-DEPLOYMENT-IDP-01
@arch-rel: REL-DEPLOYMENT-UC-01
@arch-rel: REL-DEPLOYMENT-KAFKA-01
@arch-rel: REL-DEPLOYMENT-GRAFANA-01

Executes deterministic plan/apply/rollback with the shared planner, policy and
adapters extracted from the former control-plane deployer. The control plane
and external Git pipelines both call this engine through the Deployment API;
no second deployment engine is maintained.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any, Callable, Mapping

from alembic_platform.deployment.environments import (
    EnvironmentRouter,
    reject_inline_secrets,
    transform_desired_state,
)
from alembic_platform.deployment.tokens import DexClientTokenProvider, IssuedToken

from .adapters.agent_tool import AgentToolAdapter
from .adapters.component import ComponentAdapter
from .adapters.database import UnityCatalogAdapter
from .adapters.logging import LoggingGrafanaAdapter
from .adapters.pipeline import PipelineAdapter
from .adapters.report import ReportBiAdapter
from .adapters.stream import KafkaApicurioAdapter
from .adapters.web import WebInterfaceAdapter
from .errors import (
    ConflictError,
    DomainError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationError,
)
from .planner import DeterministicPlanner, build_rollback_steps, canonical_state
from .policy import DeploymentPolicy

__all__ = [
    "IssuedToken",
    "PlatformDeploymentEngine",
    "build_default_adapters",
]


def _canonical(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {
            str(key): _canonical(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        }
    if isinstance(value, (list, tuple)):
        return [_canonical(item) for item in value]
    return value


def _sha256(value: Any) -> str:
    payload = json.dumps(
        _canonical(value), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _utc() -> datetime:
    return datetime.now(timezone.utc)


def build_default_adapters(resolved_env: Mapping[str, Any]) -> dict[str, Any]:
    targets = resolved_env.get("targets") if isinstance(resolved_env.get("targets"), Mapping) else {}
    uc_url = str(
        targets.get("unityCatalogUrl")
        or os.environ.get("PLATFORM_UC_URL")
        or os.environ.get("UNITY_CATALOG_URL")
        or "http://unitycatalog:8080/api/2.1/unity-catalog"
    )
    iceberg_url = str(
        targets.get("icebergUrl")
        or os.environ.get("PLATFORM_UC_ICEBERG_URL")
        or "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg"
    )
    exchange_url = str(
        targets.get("tokenExchangeUrl")
        or os.environ.get("PLATFORM_UC_TOKEN_EXCHANGE_URL")
        or "http://unitycatalog:8080/api/1.0/unity-control/auth/tokens"
    )
    timeout = float(os.environ.get("DEPLOYMENT_ADAPTER_TIMEOUT_SECONDS", "10"))
    database_adapter = UnityCatalogAdapter(
        base_url=uc_url,
        iceberg_url=iceberg_url,
        token_exchange_url=exchange_url,
        timeout=timeout,
    )
    adapters: dict[str, Any] = {"database": database_adapter}
    kafka_bootstrap = str(
        targets.get("kafkaBootstrapServers")
        or os.environ.get("PLATFORM_KAFKA_BOOTSTRAP_SERVERS")
        or os.environ.get("KAFKA_BOOTSTRAP_SERVERS")
        or ""
    )
    apicurio_url = str(
        targets.get("apicurioRegistryUrl")
        or os.environ.get("PLATFORM_APICURIO_REGISTRY_URL")
        or os.environ.get("APICURIO_REGISTRY_URL")
        or ""
    )
    grafana_url = str(
        targets.get("grafanaUrl")
        or os.environ.get("PLATFORM_GRAFANA_URL")
        or os.environ.get("GRAFANA_URL")
        or ""
    )
    grafana_username = os.environ.get("GRAFANA_USERNAME", "")
    grafana_password = os.environ.get("GRAFANA_PASSWORD", "")
    grafana_token = os.environ.get("GRAFANA_TOKEN", "")
    metabase_url = str(
        targets.get("metabaseUrl")
        or os.environ.get("PLATFORM_METABASE_URL")
        or os.environ.get("METABASE_URL")
        or ""
    )
    metabase_username = os.environ.get("METABASE_USERNAME", "")
    metabase_password = os.environ.get("METABASE_PASSWORD", "")
    if kafka_bootstrap and apicurio_url:
        adapters["stream"] = KafkaApicurioAdapter(
            kafka_bootstrap_servers=kafka_bootstrap,
            registry_url=apicurio_url,
            timeout=timeout,
        )
    if kafka_bootstrap and grafana_url:
        adapters["logging"] = LoggingGrafanaAdapter(
            kafka_bootstrap_servers=kafka_bootstrap,
            grafana_url=grafana_url,
            grafana_token=grafana_token,
            username=grafana_username,
            password=grafana_password,
            timeout=timeout,
        )
    if grafana_url and metabase_url:
        adapters["report"] = ReportBiAdapter(
            grafana_url=grafana_url,
            metabase_url=metabase_url,
            grafana_token=grafana_token,
            grafana_username=grafana_username,
            grafana_password=grafana_password,
            metabase_username=metabase_username,
            metabase_password=metabase_password,
            timeout=timeout,
        )
    supabase_url = os.environ.get("SUPABASE_URL", "")
    service_role_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    anon_key = os.environ.get("SUPABASE_ANON_KEY", "")
    if supabase_url and service_role_key:
        adapters["web_interface"] = WebInterfaceAdapter(
            supabase_url=supabase_url,
            service_role_key=service_role_key,
            anon_key=anon_key,
            timeout=timeout,
        )
        adapters["agent_tool"] = AgentToolAdapter(
            supabase_url=supabase_url,
            service_role_key=service_role_key,
            anon_key=anon_key,
            timeout=timeout,
        )
        dagster_url = os.environ.get("DAGSTER_GRAPHQL_URL", "")
        if dagster_url:
            adapters["pipeline"] = PipelineAdapter(
                supabase_url=supabase_url,
                service_role_key=service_role_key,
                anon_key=anon_key,
                dagster_graphql_url=dagster_url,
                timeout=timeout,
            )
    portainer_url = os.environ.get("PORTAINER_URL", "")
    if portainer_url:
        adapters["component"] = ComponentAdapter(
            portainer_url=portainer_url,
            username=os.environ.get("PORTAINER_USERNAME", ""),
            password=os.environ.get("PORTAINER_PASSWORD", ""),
            timeout=timeout,
        )
    return adapters


class PlatformDeploymentEngine:
    def __init__(
        self,
        store: Any,
        router: EnvironmentRouter,
        *,
        adapters_provider: Callable[[Mapping[str, Any]], Mapping[str, Any]] | None = None,
        token_provider: Callable[[Mapping[str, Any]], IssuedToken] | None = None,
        clock: Callable[[], datetime] = _utc,
    ) -> None:
        self.store = store
        self.router = router
        self.adapters_provider = adapters_provider or build_default_adapters
        self.token_provider = token_provider or DexClientTokenProvider(
            token_url=os.environ.get("DEX_TOKEN_URL", "http://dex:5556/token"),
            timeout=float(os.environ.get("DEPLOYMENT_TOKEN_TIMEOUT_SECONDS", "10")),
        )
        self.planner = DeterministicPlanner()
        self.policy = DeploymentPolicy()
        self.clock = clock

    # ------------------------------------------------------------------
    # Versions
    # ------------------------------------------------------------------
    def store_version(
        self,
        *,
        project_id: str,
        version: str,
        desired_state: Mapping[str, Any],
        metadata: Mapping[str, Any] | None,
        actor: str,
    ) -> tuple[dict[str, Any], bool]:
        if not isinstance(desired_state, Mapping) or not desired_state:
            raise ValidationError("desiredState must be a non-empty object")
        if metadata is not None and not isinstance(metadata, Mapping):
            raise ValidationError("metadata must be an object")
        reject_inline_secrets(desired_state)
        if metadata:
            reject_inline_secrets(metadata, path="metadata")
        sha256 = _sha256(desired_state)
        record, created = self.store.save_version(
            project_id=project_id,
            version=version,
            desired_state=desired_state,
            sha256=sha256,
            metadata=metadata,
            created_by=actor,
        )
        if created:
            self.store.record_audit(
                {
                    "action": "deployment.version.stored",
                    "projectId": project_id,
                    "environment": "",
                    "outcome": "success",
                    "actor": actor,
                    "metadata": {"version": version, "sha256": sha256},
                }
            )
        return record, created

    def get_version(self, project_id: str, version: str) -> dict[str, Any] | None:
        return self.store.get_version(project_id, version)

    # ------------------------------------------------------------------
    # Deployments
    # ------------------------------------------------------------------
    def deploy(
        self,
        *,
        action: str,
        project_id: str,
        environment: str,
        workspace_id: str | None = None,
        desired_state: Mapping[str, Any] | None = None,
        version_ref: str | None = None,
        source: Mapping[str, Any] | None = None,
        idempotency_key: str | None = None,
        plan_hash: str | None = None,
        actor: str,
    ) -> tuple[dict[str, Any], bool]:
        if action not in ("plan", "apply", "rollback"):
            raise ValidationError("action must be plan, apply or rollback")
        logical_workspace = str(workspace_id or project_id)
        source_dict = dict(source or {})
        fingerprint = _sha256(
            {
                "projectId": project_id,
                "workspaceId": logical_workspace,
                "environment": environment,
                "action": action,
                "desiredState": desired_state,
                "versionRef": version_ref,
                "source": source_dict,
                "planHash": plan_hash,
            }
        )
        if idempotency_key:
            existing = self.store.get_by_idempotency(
                project_id, environment, idempotency_key
            )
            if existing is not None:
                if existing.get("requestFingerprint") != fingerprint:
                    raise ConflictError(
                        "idempotency key was reused with a different request"
                    )
                return existing, True
        if action == "rollback":
            return self._rollback(
                project_id=project_id,
                environment=environment,
                logical_workspace=logical_workspace,
                source=source_dict,
                idempotency_key=idempotency_key,
                fingerprint=fingerprint,
                plan_hash=plan_hash,
                actor=actor,
            )
        desired, normalized_version_ref = self._resolve_desired(
            project_id, desired_state, version_ref
        )
        resolved_env = self.router.resolve(environment)
        transformed = transform_desired_state(environment, desired, resolved_env)
        assets = transformed["assets"]
        workspace_label = str(
            workspace_id or transformed.get("workspaceName") or project_id
        )
        plan_workspace_id = f"{project_id}:{workspace_label}:{environment}"
        token = self.token_provider(resolved_env)
        adapters = self._adapters(resolved_env)
        for asset in assets:
            self._adapter_for(adapters, asset)
        observations = self._observe(assets, adapters, token)
        plan = self.planner.build_plan(
            workspace_id=plan_workspace_id,
            assets=assets,
            observations=observations,
            action="apply",
            gate_result={},
            target_id=environment,
        )
        gate = self.policy.evaluate(
            deployment={"initiator": actor},
            assets=assets,
            snapshots={},
            approvals=[],
            action="apply",
            now=self.clock(),
            require_approval=False,
            check_trust=False,
        )
        plan["gateResult"] = gate
        if not gate.get("allowed", True):
            raise DomainError(
                409,
                "deployment_gate_blocked",
                "deployment policy gate blocked the plan",
                details={"reasons": gate.get("reasons", [])},
            )
        if action == "plan":
            record_payload = self._record_payload(
                project_id=project_id,
                workspace_id=workspace_label,
                environment=environment,
                action="plan",
                status="planned",
                plan=plan,
                resolved_state={"assets": assets},
                desired_state=desired,
                version_ref=normalized_version_ref,
                source=source_dict,
                idempotency_key=idempotency_key,
                fingerprint=fingerprint,
                result={"planned": True},
                actor=actor,
            )
            record, replayed = self.store.create_deployment(record_payload)
            if not replayed:
                self.store.record_audit(
                    {
                        "action": "deployment.planned",
                        "projectId": project_id,
                        "environment": environment,
                        "deploymentId": record["id"],
                        "outcome": "success",
                        "actor": actor,
                        "metadata": {
                            "planHash": record["planHash"],
                            "steps": len(record["steps"]),
                            "source": source_dict,
                        },
                    }
                )
            return record, replayed
        if plan_hash and plan_hash != plan["planHash"]:
            raise DomainError(
                409,
                "plan_stale",
                "planHash does not match the current desired/observed state; request a new plan",
                details={
                    "expectedPlanHash": plan["planHash"],
                    "providedPlanHash": plan_hash,
                },
            )
        record_payload = self._record_payload(
            project_id=project_id,
            workspace_id=workspace_label,
            environment=environment,
            action="apply",
            status="applying",
            plan=plan,
            resolved_state={"assets": assets},
            desired_state=desired,
            version_ref=normalized_version_ref,
            source=source_dict,
            idempotency_key=idempotency_key,
            fingerprint=fingerprint,
            result={},
            actor=actor,
        )
        record, replayed = self.store.create_deployment(record_payload)
        if replayed:
            return record, True
        self.store.record_audit(
            {
                "action": "deployment.requested",
                "projectId": project_id,
                "environment": environment,
                "deploymentId": record["id"],
                "outcome": "success",
                "actor": actor,
                "metadata": {
                    "action": "apply",
                    "planHash": plan["planHash"],
                    "source": source_dict,
                },
            }
        )
        return self._execute(
            record=record,
            assets=assets,
            adapters=adapters,
            token=token,
            action="apply",
            actor=actor,
        )

    def _adapters(self, resolved_env: Mapping[str, Any]) -> Mapping[str, Any]:
        try:
            return self.adapters_provider(resolved_env)
        except ServiceUnavailableError:
            raise
        except Exception as exc:  # noqa: BLE001 - never leak configuration details
            raise ServiceUnavailableError(
                "deployment adapters are unavailable",
                code="adapter_unavailable",
            ) from exc

    @staticmethod
    def _adapter_for(adapters: Mapping[str, Any], asset: Mapping[str, Any]) -> Any:
        adapter = adapters.get(str(asset.get("kind") or ""))
        if adapter is None:
            raise ValidationError(
                f"deployment adapter does not support asset kind {asset.get('kind')!r}"
            )
        return adapter

    @staticmethod
    def _aliases(asset: Mapping[str, Any], token: IssuedToken) -> dict[str, str]:
        principal = asset.get("servicePrincipal")
        if isinstance(principal, str) and principal and token.subject:
            return {principal: token.subject}
        return {}

    def _observe(
        self,
        assets: list[Mapping[str, Any]],
        adapters: Mapping[str, Any],
        token: IssuedToken,
    ) -> dict[str, dict[str, Any] | None]:
        observations: dict[str, dict[str, Any] | None] = {}
        for asset in sorted(assets, key=lambda item: str(item["id"])):
            adapter = self._adapter_for(adapters, asset)
            try:
                observations[str(asset["id"])] = adapter.observe(
                    asset,
                    token=token.token,
                    principal_aliases=self._aliases(asset, token),
                )
            except DomainError:
                raise
            except Exception as exc:  # noqa: BLE001 - sanitize adapter failures
                raise ServiceUnavailableError(
                    "deployment adapter observation failed",
                    code="adapter_unavailable",
                ) from exc
        return observations

    def _resolve_desired(
        self,
        project_id: str,
        desired_state: Mapping[str, Any] | None,
        version_ref: str | None,
    ) -> tuple[Mapping[str, Any], str | None]:
        if bool(desired_state is not None) == bool(version_ref is not None):
            raise ValidationError(
                "provide exactly one of desiredState or versionRef for plan/apply"
            )
        if version_ref is not None:
            if not isinstance(version_ref, str) or "@" not in version_ref:
                raise ValidationError("versionRef must use projectId@version format")
            ref_project, ref_version = version_ref.split("@", 1)
            if ref_project != project_id or not ref_version:
                raise ValidationError(
                    "versionRef must reference the same project in projectId@version format"
                )
            stored = self.store.get_version(project_id, ref_version)
            if stored is None:
                raise NotFoundError(
                    f"project version {version_ref!r} not found"
                )
            return stored["desiredState"], version_ref
        if not isinstance(desired_state, Mapping):
            raise ValidationError("desiredState must be an object")
        return desired_state, None

    def _record_payload(
        self,
        *,
        project_id: str,
        workspace_id: str,
        environment: str,
        action: str,
        status: str,
        plan: Mapping[str, Any],
        resolved_state: Mapping[str, Any],
        desired_state: Mapping[str, Any] | None,
        version_ref: str | None,
        source: Mapping[str, Any],
        idempotency_key: str | None,
        fingerprint: str,
        result: Mapping[str, Any],
        actor: str,
    ) -> dict[str, Any]:
        return {
            "projectId": project_id,
            "workspaceId": workspace_id,
            "environment": environment,
            "action": action,
            "status": status,
            "planHash": str(plan.get("planHash") or ""),
            "summary": str(plan.get("summary") or ""),
            "steps": copy.deepcopy(list(plan.get("steps") or [])),
            "plan": copy.deepcopy(dict(plan)),
            "resolvedState": copy.deepcopy(dict(resolved_state)),
            "desiredState": copy.deepcopy(dict(desired_state)) if desired_state is not None else None,
            "versionRef": version_ref,
            "source": copy.deepcopy(dict(source)),
            "idempotencyKey": idempotency_key,
            "requestFingerprint": fingerprint,
            "result": copy.deepcopy(dict(result)),
            "error": None,
            "createdBy": actor,
        }

    def _execute(
        self,
        *,
        record: Mapping[str, Any],
        assets: list[Mapping[str, Any]],
        adapters: Mapping[str, Any],
        token: IssuedToken,
        action: str,
        actor: str,
        previous_deployment: Mapping[str, Any] | None = None,
    ) -> tuple[dict[str, Any], bool]:
        deployment_id = str(record["id"])
        plan = record.get("plan") or {}
        assets_by_id = {str(asset["id"]): asset for asset in assets}
        for step in plan.get("steps") or []:
            step_id = str(step["stepId"])
            asset_id = str(step["assetId"])
            operation = str(step["operation"])
            asset = assets_by_id.get(asset_id)
            if asset is None:
                raise NotFoundError(f"asset {asset_id!r} not found in deployment state")
            adapter = self._adapter_for(adapters, asset)
            if action == "apply" and operation == "noop":
                self.store.record_action(
                    {
                        "deploymentId": deployment_id,
                        "stepId": step_id,
                        "assetId": asset_id,
                        "operation": operation,
                        "status": "noop",
                        "beforeState": step.get("beforeState"),
                        "afterState": step.get("afterState"),
                        "executedAs": str(asset.get("servicePrincipal") or token.subject),
                    }
                )
                continue
            try:
                result_state = adapter.converge(
                    step.get("afterState"),
                    step.get("beforeState"),
                    token=token.token,
                    principal_aliases=self._aliases(asset, token),
                )
            except Exception as exc:  # noqa: BLE001 - fail closed and sanitize
                safe = exc.__class__.__name__
                self.store.record_action(
                    {
                        "deploymentId": deployment_id,
                        "stepId": step_id,
                        "assetId": asset_id,
                        "operation": operation,
                        "status": "failed",
                        "beforeState": step.get("beforeState"),
                        "afterState": None,
                        "executedAs": str(asset.get("servicePrincipal") or token.subject),
                        "error": safe,
                    }
                )
                updated = self.store.update_deployment(
                    deployment_id, status="failed", error=safe
                )
                self.store.record_audit(
                    {
                        "action": "deployment.failed",
                        "projectId": record["projectId"],
                        "environment": record["environment"],
                        "deploymentId": deployment_id,
                        "outcome": "failed",
                        "actor": actor,
                        "metadata": {
                            "stepId": step_id,
                            "assetId": asset_id,
                            "error": safe,
                        },
                    }
                )
                raise DomainError(
                    502,
                    "deployment_failed",
                    "deployment failed during adapter execution",
                    details={"deploymentId": deployment_id, "error": safe},
                ) from None
            status = "succeeded" if action == "apply" else "rolled_back"
            self.store.record_action(
                {
                    "deploymentId": deployment_id,
                    "stepId": step_id,
                    "assetId": asset_id,
                    "operation": operation,
                    "status": status,
                    "beforeState": step.get("beforeState"),
                    "afterState": result_state,
                    "executedAs": str(asset.get("servicePrincipal") or token.subject),
                }
            )
        final_status = "applied" if action == "apply" else "rolled_back"
        updated = self.store.update_deployment(
            deployment_id,
            status=final_status,
            result={
                "summary": plan.get("summary"),
                "stepCount": len(plan.get("steps") or []),
                "status": final_status,
            },
        )
        if action == "rollback" and previous_deployment is not None:
            self.store.update_deployment(
                previous_deployment["id"],
                status="rolled_back",
                summary=f"rolled back by {deployment_id}",
            )
        self.store.record_audit(
            {
                "action": "deployment.applied" if action == "apply" else "deployment.rolled_back",
                "projectId": record["projectId"],
                "environment": record["environment"],
                "deploymentId": deployment_id,
                "outcome": "success",
                "actor": actor,
                "metadata": {
                    "planHash": record["planHash"],
                    "steps": len(plan.get("steps") or []),
                    "source": record.get("source") or {},
                },
            }
        )
        return updated, False

    def _rollback(
        self,
        *,
        project_id: str,
        environment: str,
        logical_workspace: str,
        source: Mapping[str, Any],
        idempotency_key: str | None,
        fingerprint: str,
        plan_hash: str | None,
        actor: str,
    ) -> tuple[dict[str, Any], bool]:
        candidates = self.store.list_applied_deployments(
            project_id=project_id,
            workspace_id=logical_workspace,
            environment=environment,
        )
        if not candidates:
            raise DomainError(
                422,
                "no_applied_deployment",
                "no applied deployment is available to roll back",
            )
        latest = None
        rollback_steps: list[dict[str, Any]] = []
        for candidate in candidates:
            steps = build_rollback_steps(
                self.store.list_actions(candidate["id"])
            )
            if steps:
                latest = candidate
                rollback_steps = steps
                break
        if latest is None:
            raise DomainError(
                422,
                "no_applied_deployment",
                "no reversible actions are available to roll back",
            )
        resolved_env = self.router.resolve(environment)
        token = self.token_provider(resolved_env)
        adapters = self._adapters(resolved_env)
        assets = list((latest.get("resolvedState") or {}).get("assets") or [])
        for asset in assets:
            self._adapter_for(adapters, asset)
        plan_workspace_id = f"{project_id}:{logical_workspace}:{environment}"
        plan = self.planner.build_plan(
            workspace_id=plan_workspace_id,
            assets=assets,
            observations={},
            action="rollback",
            rollback_steps=rollback_steps,
            gate_result={},
            target_id=environment,
        )
        gate = self.policy.evaluate(
            deployment={"initiator": actor},
            assets=assets,
            snapshots={},
            approvals=[],
            action="rollback",
            now=self.clock(),
            require_approval=False,
            check_trust=False,
        )
        plan["gateResult"] = gate
        if plan_hash and plan_hash != plan["planHash"]:
            raise DomainError(
                409,
                "plan_stale",
                "planHash does not match the current rollback plan",
                details={
                    "expectedPlanHash": plan["planHash"],
                    "providedPlanHash": plan_hash,
                },
            )
        payload = self._record_payload(
            project_id=project_id,
            workspace_id=logical_workspace,
            environment=environment,
            action="rollback",
            status="applying",
            plan=plan,
            resolved_state={"assets": assets},
            desired_state=None,
            version_ref=None,
            source=source,
            idempotency_key=idempotency_key,
            fingerprint=fingerprint,
            result={},
            actor=actor,
        )
        record, replayed = self.store.create_deployment(payload)
        if replayed:
            return record, True
        return self._execute(
            record=record,
            assets=assets,
            adapters=adapters,
            token=token,
            action="rollback",
            actor=actor,
            previous_deployment=latest,
        )
