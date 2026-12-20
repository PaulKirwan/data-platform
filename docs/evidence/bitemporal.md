# Bi-temporal serving view verification (DEC-DP-021)

- date: 2026-12-06
- surfaces: serving API `/bitemporal/*`, Prometheus `bitemporal_*`, Grafana `platform-bitemporal`
- semantics: valid time = `pickup_datetime`; transaction time = Iceberg snapshot timestamp

## Verified

| Check | Result |
| :--- | :--- |
| `/bitemporal/snapshots` exposes the Iceberg commit history | ✓ 30 commits; first 367 rows, latest 3,232 |
| `/bitemporal/summary` as of now, valid window 2024-05-01..03 | ✓ 3,226 rows, revenue 149,548.98 |
| As-of the first snapshot (valid window unbounded) | ✓ 367 rows — transaction-time state is real, not a filter on the current table |
| `/bitemporal/summary` before the first commit | ✓ HTTP 404 |
| `/metrics` exposes `bitemporal_current_*`, `bitemporal_snapshot_*`, `bitemporal_event_*` | ✓ |
| Prometheus scrapes the new gauges | ✓ `bitemporal_current_rows=3232` |
| Grafana dashboard `Trips — bi-temporal view` (`platform-bitemporal`) | ✓ 9 panels, core Prometheus datasource only |
| Dashboard top: stats, transaction-time bars, valid-time bars | ✓ |
| Dashboard bottom: snapshot history table + point-in-time query examples | ✓ |

## Design notes

- **Two axes, side by side.** The dashboard shows the latest curated state,
  the transaction-time commit history (snapshot timestamp → total records),
  and the current valid-time distribution (pickup date → rows). The JSON
  endpoint provides the arbitrary valid × transaction intersection; the
  dashboard stays plugin-free.
- **Transaction time comes from Iceberg metadata**, not a parallel audit
  table: each snapshot's `total-records`/`added-records` and timestamp are
  read from the snapshot summary.
- **`as_of` is inclusive at the snapshot level**: pick the newest snapshot whose
  `timestamp_ms` is ≤ the requested transaction time, then scan exactly that
  snapshot. `valid_from` is inclusive and `valid_to` exclusive.
- **Why not Infinity?** The installed Infinity 3.4.1 datasource queried fine
  server-side but its panels stayed empty in Grafana 11.3 (documented in
  `docs/evidence/apps-verification.md`). The dashboard therefore uses the core
  Prometheus datasource, matching the platform's plugin-free dashboard rule.

## Reproduction

```bash
curl -sS http://127.0.0.1:8002/bitemporal/snapshots
curl -sSG http://127.0.0.1:8002/bitemporal/summary \
  --data-urlencode 'valid_from=2024-05-01T00:00:00Z' \
  --data-urlencode 'valid_to=2024-05-03T00:00:00Z' \
  --data-urlencode 'as_of=2026-12-06T15:00:00Z'
curl -sS http://127.0.0.1:8002/metrics | grep '^bitemporal_'
```

`compose/verify/serving/verify-apps.sh` covers the snapshot history, valid-time rows, as-of
historical state, Prometheus scrape and dashboard provisioning.
