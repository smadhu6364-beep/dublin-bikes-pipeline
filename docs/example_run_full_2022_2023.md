# Pipeline run 20261214T210137

- Status: **PASSED**
- Engine: sql  |  Target: duckdb
- Runtime: 19.6 s

## Ingest

| Month | Action | Rows |
|---|---|---|
| 2022-01 | skipped | 163,699 |
| 2022-02 | skipped | 147,840 |
| 2022-03 | skipped | 163,460 |
| 2022-04 | skipped | 158,461 |
| 2022-05 | skipped | 166,544 |
| 2022-06 | skipped | 161,280 |
| 2022-07 | skipped | 166,754 |
| 2022-08 | skipped | 168,144 |
| 2022-09 | skipped | 154,923 |
| 2022-10 | skipped | 168,433 |
| 2022-11 | skipped | 162,607 |
| 2022-12 | skipped | 168,144 |
| 2023-01 | skipped | 168,144 |
| 2023-02 | skipped | 152,903 |
| 2023-03 | skipped | 169,844 |
| 2023-04 | skipped | 164,160 |
| 2023-05 | skipped | 169,367 |
| 2023-06 | skipped | 163,590 |
| 2023-07 | skipped | 169,632 |
| 2023-08 | skipped | 169,404 |
| 2023-09 | skipped | 164,046 |
| 2023-10 | skipped | 169,746 |
| 2023-11 | skipped | 164,046 |
| 2023-12 | skipped | 169,518 |

## Row counts

| Table | Rows |
|---|---|
| stg_snapshots | 3,944,689 |
| dim_station | 115 |
| fct_station_daily | 82,359 |
| fct_network_daily | 730 |

## Quality checks

| Check | Severity | Violations | Result |
|---|---|---|---|
| capacity_bound | error | 0 | PASS |
| freshness_marts | error | 0 | PASS |
| freshness_source | error | 0 | PASS |
| marts_reconcile | error | 0 | PASS |
| not_null_keys | error | 0 | PASS |
| poll_completeness | error | 0 | PASS |
| raw_exact_duplicates | warn | 0 | PASS |
| schema_columns | error | 0 | PASS |
| station_update_lag | warn | 1 | WARN |
| unique_station_poll | error | 0 | PASS |
| valid_status | error | 0 | PASS |
