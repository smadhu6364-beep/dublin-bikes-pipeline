# CV bullets and LinkedIn draft (all numbers measured 14 Dec 2026, see README)

## CV bullets

- Built an incremental ELT pipeline in Python, DuckDB and dbt that ingests 24 monthly Dublin Bikes files (3.94M rows,
  408 MB CSV to 18 MB Parquet) through raw, staging and mart layers; re-runs are idempotent (SHA-256 file ledger) and
  a full 2-year build takes 31 s on a laptop.
- Wrote a data-quality gate of 11 SQL assertions (schema, nulls, duplicates, poll completeness, capacity bounds,
  freshness, reconciliation) plus 14 dbt tests and 16 pytest tests, run in a GitHub Actions workflow; the marts
  reconcile exactly with my earlier analysis (51.3 movements per station-day in 2023).

(Do not write "deployed to BigQuery" or "CI on GitHub" until those have actually run.)

## LinkedIn post (draft)

Last month I analysed two years of Dublin Bikes data with SQL. This month I asked: what if this had to run every month
without me watching it?

So I rebuilt the loading as a proper pipeline:
- New or changed monthly files are picked up; unchanged ones are skipped (re-runs change nothing)
- Raw -> staging -> marts, stored as Parquet (408 MB of CSV became 18 MB)
- 11 SQL quality checks that stop the run if the data breaks a rule, e.g. more bikes than docks
- The same models in dbt, with 14 dbt tests, and a test that both versions give identical numbers
- A run report every time: rows, runtime, pass/fail per check

Full 2 years, 3.94M rows: 31 seconds on my laptop. All checks pass except one warning, and it was a real find:
the operator's test dock reports stale data 99% of the time (it is already excluded).

Next step: running the same marts on BigQuery. The SQL is written; I haven't run it there yet.

Code: [link once pushed]
#DataEngineering #dbt #DuckDB #Python #SQL #Dublin
