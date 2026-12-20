# OpenLineage and Marquez

OpenLineage captures Spark dataset/job/run lineage and sends it to Marquez
(`127.0.0.1:13003` UI, `127.0.0.1:15000` API). Spark 4.1 entrypoints load the
OpenLineage listener jar from `iac/spike/jars/` and post events to
`http://marquez:5000` under namespace `data-platform`.

```bash
curl -fsS http://127.0.0.1:15000/api/v1/namespaces/data-platform/jobs
curl -fsS http://127.0.0.1:15000/api/v1/namespaces/data-platform/jobs/sts
```

`compose/verify/serving/verify-apps.sh` runs
`src/alembic_platform/compute/pipelines/lineage_probe.py`, which reads
`unity.kappa.trips`, writes a small JSON summary and verifies that Marquez
stores a completed run with an output dataset. Lineage emission is
asynchronous and never fails Spark jobs. See
[Lineage and Supabase](../../serving/guides/lineage-supabase.md) for the
combined operations guide.
