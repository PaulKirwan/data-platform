"""Dagster orchestration for the platform's batch and maintenance jobs.

The jobs call the already-running compose services instead of duplicating
their runtime dependencies:

- ``exports`` runs the Gold Export Publisher in the serving container.
- ``reconcile`` and ``maintenance`` submit Spark jobs in the Spark Connect
  container, which has the Iceberg jars and the pipeline mount.
- ``smoke`` proves the Docker socket connection with a one-shot container.

ArchID = "SYS-DATA-PLATFORM.CNT-ORCH"
ArchID = "SYS-DATA-PLATFORM.CNT-ORCH.CMP-SCHEDULER"
@arch-rel: REL-ORCH-SPARK-01
@arch-rel: REL-ORCH-SERVING-01
"""
from __future__ import annotations

import os

import docker
from dagster import Definitions, ScheduleDefinition, get_dagster_logger, job, op

SPARK_CONTAINER = os.environ.get("SPARK_CONTAINER", "data-platform-spark-connect-1")
SERVING_CONTAINER = os.environ.get("SERVING_CONTAINER", "data-platform-serving-1")
SPARK_JARS = (
    "/opt/jars/iceberg-spark-runtime-4.1_2.13-1.11.0.jar,"
    "/opt/jars/iceberg-aws-bundle-1.11.0.jar"
)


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
    output = _exec(
        SERVING_CONTAINER,
        ["python", "/app/apps/pipelines/exports.py"],
        environment={"UC_TOKEN_FILE": "/tokens/platform.token"},
    )
    get_dagster_logger().info(output[-2000:])
    return output


@op
def reconcile() -> str:
    output = _spark_submit("reconcile.py")
    get_dagster_logger().info(output[-2000:])
    return output


@op
def maintain_iceberg() -> str:
    output = _spark_submit("maintenance.py")
    get_dagster_logger().info(output[-2000:])
    return output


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
def daily_platform() -> None:
    publish_exports()
    reconcile()
    maintain_iceberg()


definitions = Definitions(
    jobs=[smoke_job, export_job, reconcile_job, maintenance_job, daily_platform],
    schedules=[
        ScheduleDefinition(
            name="daily_platform_schedule",
            job=daily_platform,
            cron_schedule="0 2 * * *",
            execution_timezone="UTC",
        )
    ],
)
