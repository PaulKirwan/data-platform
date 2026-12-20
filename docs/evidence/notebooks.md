# Example notebooks verification (CNT-NOTEBOOKS.CMP-EXAMPLES)

- date: 2026-12-06
- service: `jupyter` (profile `apps`), `http://127.0.0.1:8888` (token `platform`)
- image: `data-platform/jupyter:latest` (JupyterLab 4, PySpark 4.1.4, requests, matplotlib)

## Notebooks

| Notebook | Purpose | Verified |
| :--- | :--- | :--- |
| `01_lakehouse_tour.ipynb` | Spark Connect + Iceberg SQL: catalog/schema discovery, engine row counts, vendor revenue, chart, pickup hotspots, hourly volume, DQ/freshness, BI export | ✓ `NOTEBOOK-01-OK` |
| `02_platform_apis.ipynb` | Serving, semantic (Ossie) and ontology APIs plus the portal: summaries, metric definitions and execution over Kyuubi, entity relations, gallery metadata | ✓ `NOTEBOOK-02-OK` |
| `demo.ipynb` | Minimal Spark Connect smoke test used by the harness | ✓ `NOTEBOOK-OK` |

## Layout

- Curated examples are mounted **read-only** at `/work/examples`.
- User notebooks persist on the writable bind mount `data/notebooks/` at
  `/work/notebooks`.
- JupyterLab opens in `/work`, so both trees are visible.

## Findings

1. **In-network ports differ from host mappings.** The semantic API listens on
   container port **8000** (host `127.0.0.1:8001`); the serving and ontology
   APIs use 8002 and 8004 on both sides. The notebook uses service DNS names
   and in-network ports.
2. **Metric execution is the governed path.** `POST /metrics/{name}/query`
   runs the Ossie SQL over Kyuubi JDBC; the notebook therefore demonstrates
   the same path BI uses, not a duplicate local query.
3. **The sidecar's persistence claim is now true.** The previous model said
   notebooks persist in `data/notebooks/`, but compose mounted only the
   read-only examples tree. The workspace now has both mounts, and the model
   records the split.

## Reproduction

`compose/verify/serving/verify-apps.sh` executes all three notebooks with
`jupyter nbconvert --execute` and greps for their markers.
