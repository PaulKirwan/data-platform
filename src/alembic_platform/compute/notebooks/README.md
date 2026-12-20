# Example notebooks

Mounted read-only at `/work/examples` in JupyterLab (`http://127.0.0.1:8888`,
token `platform`). User notebooks live in `/work/notebooks`, backed by the
host `data/notebooks/` tree.

| Notebook | What it covers |
| :--- | :--- |
| `01_lakehouse_tour.ipynb` | Spark Connect + Iceberg SQL: catalog discovery, engine row counts, vendor revenue, a chart, pickup hotspots, hourly volume, DQ/freshness, the BI export |
| `02_platform_apis.ipynb` | Serving, semantic (Ossie), ontology and portal APIs; metric execution through Kyuubi; joining the surfaces |
| `demo.ipynb` | Minimal Spark Connect smoke test used by `compose/verify/serving/verify-apps.sh` |

All three are executed by the verification harness (`jupyter nbconvert
--execute`), so they stay runnable. See `docs/evidence/notebooks.md`.
