# Dublin Bikes ELT pipeline (Python + DuckDB + Parquet + dbt)

A production-style batch pipeline built on top of my earlier SQL analysis project
([dublin-bikes-sql](../dublin-bikes-sql)). That project loaded 24 CSVs in one go and answered 12 business questions.
This one turns the loading into a pipeline you could run every month: incremental ingest, layered storage,
a data-quality gate that stops bad data, a run log, dbt models with tests, and CI.

**Data:** Dublin Bikes station snapshots from Smart Dublin (CC-BY 4.0), Jan 2022 - Dec 2023, 24 monthly CSVs,
3,944,689 rows. Each row is one station at one ~30-minute poll. There are **no trip records**: "movements" below are
changes in docked bikes between polls, a lower-bound proxy for rentals plus returns (vans moving bikes also count).

## Architecture

```mermaid
flowchart LR
    A[Smart Dublin CSVs<br/>dublinbikes_YYYY-MM.csv] -->|ingest.py<br/>SHA-256 ledger, skip unchanged| B[(raw/ Parquet<br/>month=YYYY-MM)]
    B -->|staging SQL or dbt<br/>type, dedupe, flag test dock| C[(stg_snapshots<br/>+ staging/ Parquet)]
    C --> D[dim_station]
    C --> E[fct_station_daily]
    E --> F[fct_network_daily]
    D & E & F --> G{Quality gate<br/>11 SQL assertions}
    G -->|any error-level fail| H[exit 1 + report]
    G -->|pass| I[runs/*.md + *.json<br/>meta.run_log]
    I -.->|--target bigquery<br/>UNTESTED| J[(BigQuery)]
```

| Layer | Where | Contents |
|---|---|---|
| raw | `data/lake/raw/month=YYYY-MM/data.parquet` | Every CSV column as text, exactly as published, plus source file and ingest time |
| staging | `stg_snapshots` table + `data/lake/staging/source_month=YYYY-MM/` | Typed; one row per (station, poll); operator test dock flagged |
| marts | `dim_station`, `fct_station_daily`, `fct_network_daily` in `data/warehouse.duckdb` | Daily polls, empty/full/healthy polls, movements per station and for the network |
| meta | `meta.ingest_log`, `meta.run_log` | Which file version was loaded per month; status, runtime and checks per run |

## How to run

```bash
pip install -r requirements.txt
python -m pipeline.run                                   # committed sample (2 months x 3 days), plain-SQL engine
python -m pipeline.run --engine dbt                      # same, but models built by dbt-duckdb (+ dbt tests)
python -m pipeline.run --source ../dublin-bikes-sql/data/raw --expect-through "2023-12-31 23:59:59"   # full 2 years
pytest -q                                                # test suite
ruff check . && ruff format --check .                    # lint
```

Get the full data with `scripts/download.py` in the dublin-bikes-sql repo. The run prints a one-line verdict and writes
`runs/<run_id>.md`, `runs/<run_id>.json` and `runs/latest.md`. Exit code 1 means the quality gate failed.
An example full-data report is in [docs/example_run_full_2022_2023.md](docs/example_run_full_2022_2023.md).

**Engines:** dbt-core 1.12.7 with dbt-duckdb 1.9.1 installed cleanly, so both exist. The default is plain SQL files run
in order by `pipeline/transform.py` (fast, no extra tooling); `--engine dbt` builds the same models from `dbt/`.
A test (`tests/test_dbt_parity.py`) checks both engines produce identical marts.

## Measured results (my laptop, Windows 11, Python 3.11, 14 Dec 2026)

| What | Number |
|---|---|
| Input | 24 CSVs, 408 MB, 3,944,689 rows |
| Raw layer as Parquet (zstd) | 18 MB |
| First full run (ingest 24 months + build + 11 checks), SQL engine | 31.4 s |
| Re-run with nothing changed (all 24 months skipped) | 13.4 - 19.6 s (rebuilds marts and re-checks) |
| Full run, dbt engine | 45.2 s |
| Marts | 115 stations, 82,359 station-days, 730 network-days |
| Quality checks on full data | 10/11 pass; 1 warning, 0 errors (below) |
| Sample run in CI (32,544 rows) | about 1 s |
| pytest | 16 tests, all passing (48-67 s across runs, mostly the dbt parity test) |
| dbt | 4 models + 14 dbt tests, all passing |
| Lint | ruff check + ruff format, clean |

**Reconciliation with the original project:** the marts reproduce dublin-bikes-sql exactly: 51.9 movements per
station-day in 2022 and 51.3 in 2023 (its Q3), and 71.51% healthy polls in 2023 (its Q12).

**The one warning:** station 507 (Oriel Street Test Terminal, the operator's test dock) has a last-update time over
1 hour older than the poll in 99.2% of its polls. It is already excluded from all marts. This is a `warn`, so the run
continues.

## Data-quality gate

Each file in `sql/quality/` returns the rows that break a rule; zero rows means pass. A header line
`-- severity: error|warn` decides whether a failure stops the run.

| Check | Severity | Rule |
|---|---|---|
| `schema_columns` | error | All 10 typed staging columns exist with the right type |
| `not_null_keys` | error | No NULL station, time, bikes, free stands, docks or status |
| `unique_station_poll` | error | One row per (station_id, polled_at) |
| `raw_exact_duplicates` | warn | Exact duplicate raw rows (staging removes them) |
| `capacity_bound` | error | bikes + free stands <= dock total; no negatives |
| `valid_status` | error | Status is OPEN or CLOSED |
| `poll_completeness` | error | Each month has >= 95% of expected 48 polls per station-day (full data: all months pass) |
| `freshness_marts` | error | Latest mart day = latest staging day (marts are not stale) |
| `freshness_source` | error | Newest poll within 24 h of `--expect-through` (only when that flag is given) |
| `station_update_lag` | warn | Stations reporting stale data in > 5% of polls |
| `marts_reconcile` | error | Polls in `fct_station_daily` = non-test polls in staging |

Schema drift (renamed or missing CSV columns) is rejected earlier, at ingest.

The pytest suite proves the gate works by injecting bad rows into a copy of the sample: an impossible capacity, an
unknown status, a blank count, a thinned month, a renamed column, an exact duplicate and a stale freshness date. It
also tests that a re-run changes nothing and that editing one month's file replaces only that month.

## CI

`.github/workflows/pipeline.yml` runs on every push: ruff lint, pytest, the pipeline on the committed sample, a second
run to prove idempotency, and a dbt build; run reports are uploaded as an artifact. **Runs on GitHub Actions on every push** (passing since 14 Dec 2026: lint, 16 pytest tests, the sample pipeline run twice, dbt build).

## BigQuery target (written, NOT run)

`sql/bigquery/` holds BigQuery versions of the three marts (`ANY_VALUE ... HAVING MAX`, `LOGICAL_OR`, `COUNTIF`,
`DATETIME_DIFF`, `SAFE_DIVIDE`), and `pipeline/bigquery.py` loads the staging Parquet into BigQuery and builds the marts.
A test parses the BigQuery SQL with sqlglot's BigQuery dialect, which catches syntax errors only.
**This path has never run against BigQuery. No GCP account has been created.** Steps to try it:

1. Sign up for Google Cloud free tier / BigQuery sandbox at https://cloud.google.com/free and create a project.
2. Install the gcloud CLI, then `gcloud auth application-default login`.
3. `pip install -r requirements-bigquery.txt`
4. PowerShell: `$env:BQ_PROJECT="your-project-id"; $env:BQ_DATASET="dublin_bikes"`
5. `python -m pipeline.run --target bigquery` (start with the sample; it is ~32k rows, well inside free limits).
6. In the BigQuery console, compare `SELECT COUNT(*), SUM(movements) FROM dublin_bikes.fct_station_daily` with the
   DuckDB result. Only then update this section to say it ran.

Known risk: DuckDB writes naive timestamps, which BigQuery should load as `DATETIME`; the BigQuery SQL assumes that.

## Limitations

- Historical archive, not a live feed: "incremental" means new or changed monthly files, not streaming. Staging and
  marts are rebuilt from all raw partitions each run (fine at 4M rows; at much larger scale they should be built
  incrementally per month).
- No orchestrator (Airflow, Dagster); scheduling would be a cron or the GitHub Actions schedule.
- Movements are a proxy, not trips. See the dublin-bikes-sql README before quoting any business number.
- CI and BigQuery are written but unverified until the repo is pushed and a GCP project exists.

## What this shows for a Data Engineering Associate role

Mapped to the SAP Data Engineering Associate (Dublin) posting:

| Posting asks for | Where it is in this repo |
|---|---|
| SQL and Python for queries, transformations, pipeline scripting | `sql/staging`, `sql/marts` (window functions, QUALIFY); `pipeline/*.py` |
| ETL/ELT concepts: ingestion, transformation, storage patterns | `pipeline/ingest.py` (idempotent, partitioned Parquet), raw -> staging -> marts layers, `dbt/` |
| Data validation, profiling and quality checks | `sql/quality/` (11 assertions), `dbt/models/schema.yml` + `dbt/tests/`, `tests/test_pipeline.py` |
| Batch pipelines that prepare structured datasets for analytics | `fct_station_daily`, `fct_network_daily` |
| Document data flows and transformation logic | This README, comments at the top of every SQL file |
| Basic automation workflows | `.github/workflows/pipeline.yml` |
| Monitoring pipeline health, flagging issues | `runs/*.md`/`*.json` per run, `meta.run_log`, non-zero exit on failure |
| Exposure to cloud platforms (SAP BTP, AWS, GCP or Azure) | `sql/bigquery/`, `pipeline/bigquery.py`: **written, not yet run** |
| Code reviews, working in increments | Small phase-by-phase commits in the git history |

Not covered: Java, SAP BTP/HANA, Spark, a real cloud deployment.
