"""Dagster orchestration for the platform's batch and maintenance jobs.

The jobs call the already-running compose services instead of duplicating
their runtime dependencies:

- ``exports`` runs the Gold Export Publisher in the serving container.
- ``reconcile`` and ``maintenance`` submit Spark jobs in the Spark Connect
  container, which has the Iceberg jars and the pipeline mount.
- ``smoke`` proves the Docker socket connection with a one-shot container.
- ``ontology`` asks the ontology API to rebuild the graph over HTTPS/JSON as
  the platform service identity.

ArchID = "SYS-DATA-PLATFORM.CNT-ORCH"
ArchID = "SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER"
@arch-rel: REL-ORCH-SPARK-01
@arch-rel: REL-ORCH-SERVING-01
@arch-rel: REL-ORCH-ONTOLOGY-01
@arch-rel: REL-ORCH-TELEMETRY-01
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import docker

sys.path.insert(0, str(Path(__file__).resolve().parent))
from telemetry import emit_log, emit_metric, emit_trace, flush
from dagster import Definitions, ScheduleDefinition, get_dagster_logger, job, op

SPARK_CONTAINER = os.environ.get("SPARK_CONTAINER", "data-platform-spark-connect-1")
SERVING_CONTAINER = os.environ.get("SERVING_CONTAINER", "data-platform-serving-1")
ONTOLOGY_URL = os.environ.get("ONTOLOGY_URL", "http://ontology-api:8004").rstrip("/")
DEX_URL = os.environ.get("DEX_URL", "http://dex:5556").rstrip("/")
CONTROL_CLIENT = os.environ.get("DEX_CONTROL_CLIENT", "svc-platform")
KEYVAULT_BROKER_URL = os.environ.get(
    "KEYVAULT_BROKER_URL", "http://keyvault-broker:8205"
).rstrip("/")
UC_TOKEN_FILE = os.environ.get("UC_TOKEN_FILE", "/tokens/platform.token")
UC_AUTH_URL = os.environ.get(
    "UC_AUTH_URL",
    "http://unitycatalog:8080/api/1.0/unity-control/auth/tokens",
)
INGEST_IMAGE = os.environ.get("INGEST_IMAGE", "data-platform/ingest:latest")
INGEST_NETWORK = os.environ.get("INGEST_NETWORK", "data-platform_default")
ZAVA_SOURCE_SECRET_REF = os.environ.get(
    "ZAVA_SOURCE_SECRET_REF", "secret://control-plane/zava/postgres"
)
ARCH_ID = "SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER"
SPARK_JARS = (
    "/opt/jars/iceberg-spark-runtime-4.1_2.13-1.11.0.jar,"
    "/opt/jars/iceberg-aws-bundle-1.11.0.jar"
)


def _emit_job(name: str, started: int, status: str = "ok") -> None:
    duration_ms = (time.time_ns() - started) / 1_000_000
    emit_metric("orchestration", ARCH_ID, "orchestration.job.duration",
                duration_ms, unit="ms", attributes={"job": name, "status": status})
    emit_log("orchestration", ARCH_ID, f"{name} {status}",
             attributes={"job": name, "status": status,
                         "duration_ms": round(duration_ms, 3)})
    emit_trace("orchestration", ARCH_ID, f"job.{name}", start_ns=started,
               end_ns=time.time_ns(), attributes={"job": name, "status": status},
               status="OK" if status == "ok" else "ERROR")
    flush(3.0)


def _exec(container_name: str, command: list[str],
          environment: dict[str, str] | None = None) -> str:
    client = docker.from_env()
    container = client.containers.get(container_name)
    result = container.exec_run(command, demux=True, environment=environment)
    stdout, stderr = result.output
    text = (stdout or b"").decode(errors="replace")
    errors = (stderr or b"").decode(errors="replace")
    if result.exit_code != 0:
        raise RuntimeError(
            f"{container_name} exited {result.exit_code}: {errors[-2000:]}"
        )
    if errors:
        get_dagster_logger().info(errors[-2000:])
    return text


def _spark_submit(script: str) -> str:
    return _exec(
        SPARK_CONTAINER,
        [
            "/opt/spark/bin/spark-submit",
            "--master",
            "local[*]",
            "--jars",
            SPARK_JARS,
            f"/opt/pipelines/{script}",
        ],
    )


def _resolve_secret(reference: str) -> str:
    token = _dex_token()
    request = urllib.request.Request(
        f"{KEYVAULT_BROKER_URL}/v1/secrets/resolve",
        data=json.dumps({"reference": reference}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"keyvault broker rejected '{reference}' with HTTP {exc.code}"
        ) from None
    except urllib.error.URLError:
        raise RuntimeError("keyvault broker unavailable") from None
    value = payload.get("value") if isinstance(payload, dict) else None
    if not isinstance(value, str) or not value:
        raise RuntimeError(f"keyvault broker returned no value for '{reference}'")
    return value


def _uc_token() -> str:
    """Exchange a fresh svc-platform Dex token for a UC access token."""
    dex_token = _dex_token()
    request = urllib.request.Request(
        UC_AUTH_URL,
        data=urllib.parse.urlencode(
            {
                "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
                "subject_token": dex_token,
                "subject_token_type": "urn:ietf:params:oauth:token-type:jwt",
                "requested_token_type": "urn:ietf:params:oauth:token-type:access_token",
            }
        ).encode(),
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"UC token exchange rejected with HTTP {exc.code}"
        ) from None
    except urllib.error.URLError:
        raise RuntimeError("UC token exchange unavailable") from None
    token = payload.get("access_token") if isinstance(payload, dict) else None
    if not isinstance(token, str) or not token:
        raise RuntimeError("UC token exchange returned no access token")
    return token


def _run_zava_ingest_container() -> str:
    password = _resolve_secret(ZAVA_SOURCE_SECRET_REF)
    environment = {
        "POSTGRES_HOST": os.environ.get("ZAVA_POSTGRES_HOST", "zava-postgres"),
        "POSTGRES_PORT": os.environ.get("ZAVA_POSTGRES_PORT", "5432"),
        "POSTGRES_DB": os.environ.get("ZAVA_POSTGRES_DB", "zava"),
        "POSTGRES_SCHEMA": os.environ.get("ZAVA_POSTGRES_SCHEMA", "retail"),
        "POSTGRES_USER": os.environ.get("ZAVA_POSTGRES_USER", "postgres"),
        "POSTGRES_PASSWORD": password,
        "ZAVA_SOURCE_SYSTEM": os.environ.get(
            "ZAVA_SOURCE_SYSTEM", "postgresql://zava-postgres:5432/zava.retail"
        ),
        "ZAVA_BRONZE_CATALOG": os.environ.get("ZAVA_BRONZE_CATALOG", "platform"),
        "ZAVA_BRONZE_SCHEMA": os.environ.get("ZAVA_BRONZE_SCHEMA", "zava_bronze"),
        "ZAVA_INGEST_RUN_ID": os.environ.get("ZAVA_INGEST_RUN_ID", "dagster-zava-bronze"),
        "UC_TOKEN": _uc_token(),
        "ICEBERG_URI": os.environ.get(
            "ICEBERG_URI",
            "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
        ),
        "S3_ENDPOINT": os.environ.get("S3_ENDPOINT", "http://lakehouse:9000"),
        "LAKEHOUSE_ROOT_USER": os.environ.get("LAKEHOUSE_ROOT_USER", ""),
        "LAKEHOUSE_ROOT_PASSWORD": os.environ.get("LAKEHOUSE_ROOT_PASSWORD", ""),
        "AWS_REGION": os.environ.get("AWS_REGION", "us-east-1"),
    }
    import docker

    client = docker.from_env()
    container = client.containers.create(
        INGEST_IMAGE,
        entrypoint=["python", "/app/zava_bronze.py"],
        environment=environment,
        network=INGEST_NETWORK,
    )
    try:
        container.start()
        result = container.wait(timeout=600)
        logs = container.logs(stdout=True, stderr=True).decode(
            errors="replace"
        )
    finally:
        try:
            container.remove(force=True)
        except Exception:  # noqa: BLE001 - best-effort cleanup
            pass
    status_code = result.get("StatusCode", 1) if isinstance(result, dict) else 1
    if status_code != 0:
        safe_logs = logs.replace(password, "[REDACTED]")[-2000:]
        raise RuntimeError(
            f"zava_bronze_ingestion container exited {status_code}: {safe_logs}"
        )
    return logs


@op
def zava_bronze_ingestion_op() -> str:
    started = time.time_ns()
    logs = _run_zava_ingest_container()
    get_dagster_logger().info(logs[-2000:])
    _emit_job("zava_bronze_ingestion", started)
    return logs


def _run_zava_transform_container(layer: str) -> str:
    environment = {
        "UC_TOKEN": _uc_token(),
        "ICEBERG_URI": os.environ.get(
            "ICEBERG_URI",
            "http://unitycatalog:8080/api/2.1/unity-catalog/iceberg",
        ),
        "S3_ENDPOINT": os.environ.get("S3_ENDPOINT", "http://lakehouse:9000"),
        "LAKEHOUSE_ROOT_USER": os.environ.get("LAKEHOUSE_ROOT_USER", ""),
        "LAKEHOUSE_ROOT_PASSWORD": os.environ.get("LAKEHOUSE_ROOT_PASSWORD", ""),
        "AWS_REGION": os.environ.get("AWS_REGION", "us-east-1"),
        "ZAVA_PLATFORM_CATALOG": os.environ.get(
            "ZAVA_BRONZE_CATALOG", "platform"
        ),
        "ZAVA_TRANSFORM_RUN_ID": f"dagster-zava-{layer}",
    }
    import docker

    client = docker.from_env()
    container = client.containers.create(
        INGEST_IMAGE,
        entrypoint=["python", "/app/zava_transformations.py", "--layer", layer],
        environment=environment,
        network=INGEST_NETWORK,
    )
    try:
        container.start()
        result = container.wait(timeout=600)
        logs = container.logs(stdout=True, stderr=True).decode(
            errors="replace"
        )
    finally:
        try:
            container.remove(force=True)
        except Exception:  # noqa: BLE001 - best-effort cleanup
            pass
    status_code = result.get("StatusCode", 1) if isinstance(result, dict) else 1
    if status_code != 0:
        raise RuntimeError(
            f"zava {layer} transformation container exited {status_code}: "
            f"{logs[-2000:]}"
        )
    return logs


@op
def zava_silver_transformation_op() -> str:
    started = time.time_ns()
    logs = _run_zava_transform_container("silver")
    get_dagster_logger().info(logs[-2000:])
    _emit_job("zava_silver_transformation", started)
    return logs


@op
def zava_gold_transformation_op() -> str:
    started = time.time_ns()
    logs = _run_zava_transform_container("gold")
    get_dagster_logger().info(logs[-2000:])
    _emit_job("zava_gold_transformation", started)
    return logs


@op
def smoke_container() -> str:
    client = docker.from_env()
    output = client.containers.run(
        "postgres:16.9",
        entrypoint=["/bin/sh"],
        command=["-c", "echo dagster-smoke"],
        remove=True,
    )
    text = output.decode().strip()
    get_dagster_logger().info(text)
    return text


@op
def publish_exports() -> str:
    started = time.time_ns()
    output = _exec(
        SERVING_CONTAINER,
        ["python", "/app/src/alembic_platform/compute/pipelines/exports.py"],
        environment={"UC_TOKEN_FILE": "/tokens/platform.token"},
    )
    get_dagster_logger().info(output[-2000:])
    _emit_job("exports", started)
    return output


@op
def reconcile() -> str:
    started = time.time_ns()
    output = _spark_submit("reconcile.py")
    get_dagster_logger().info(output[-2000:])
    _emit_job("reconcile", started)
    return output


@op
def maintain_iceberg() -> str:
    started = time.time_ns()
    output = _spark_submit("maintenance.py")
    get_dagster_logger().info(output[-2000:])
    _emit_job("maintenance", started)
    return output


def _dex_token() -> str:
    secret = os.environ.get("DEX_PLATFORM_CLIENT_SECRET", "")
    if not secret:
        raise RuntimeError(
            "DEX_PLATFORM_CLIENT_SECRET is required for the ontology rebuild call"
        )
    request = urllib.request.Request(
        f"{DEX_URL}/token",
        data=urllib.parse.urlencode(
            {
                "grant_type": "client_credentials",
                "client_id": CONTROL_CLIENT,
                "client_secret": secret,
                "scope": "openid",
            }
        ).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)["access_token"]


@op
def rebuild_ontology() -> str:
    started = time.time_ns()
    token = _dex_token()
    request = urllib.request.Request(
        f"{ONTOLOGY_URL}/rebuild",
        data=b"{}",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = json.load(response)
    text = json.dumps(payload, sort_keys=True)
    get_dagster_logger().info(text[-2000:])
    _emit_job("ontology_rebuild", started)
    return text


@job
def smoke_job() -> None:
    smoke_container()


@job
def export_job() -> None:
    publish_exports()


@job
def reconcile_job() -> None:
    reconcile()


@job
def maintenance_job() -> None:
    maintain_iceberg()


@job
def ontology_rebuild_job() -> None:
    rebuild_ontology()


@job
def zava_bronze_ingestion() -> None:
    zava_bronze_ingestion_op()


@job
def zava_silver_transformation() -> None:
    zava_silver_transformation_op()


@job
def zava_gold_transformation() -> None:
    zava_gold_transformation_op()


@job
def daily_platform() -> None:
    publish_exports()
    reconcile()
    maintain_iceberg()
    rebuild_ontology()


definitions = Definitions(
    jobs=[
        smoke_job,
        export_job,
        reconcile_job,
        maintenance_job,
        ontology_rebuild_job,
        zava_bronze_ingestion,
        zava_silver_transformation,
        zava_gold_transformation,
        daily_platform,
    ],
    schedules=[
        ScheduleDefinition(
            name="daily_platform_schedule",
            job=daily_platform,
            cron_schedule="0 2 * * *",
            execution_timezone="UTC",
        ),
        ScheduleDefinition(
            name="zava_bronze_ingestion_schedule",
            job=zava_bronze_ingestion,
            cron_schedule="0 2 * * *",
            execution_timezone="UTC",
        ),
        ScheduleDefinition(
            name="zava_silver_transformation_schedule",
            job=zava_silver_transformation,
            cron_schedule="15 2 * * *",
            execution_timezone="UTC",
        ),
        ScheduleDefinition(
            name="zava_gold_transformation_schedule",
            job=zava_gold_transformation,
            cron_schedule="30 2 * * *",
            execution_timezone="UTC",
        ),
    ],
)
