"""Pipeline entry point.

    python -m pipeline.run                                  # sample data, plain-SQL engine
    python -m pipeline.run --source ../dublin-bikes-sql/data/raw --engine dbt
    python -m pipeline.run --target bigquery                # UNTESTED, see README

Exit code 0 = all error-level checks passed; 1 = the quality gate failed (report still written).
"""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

import duckdb

from .config import Settings
from .ingest import ingest
from .quality import blocking_failures, run_checks
from .report import write_report
from .transform import export_staging, run_models

TABLES = ["stg_snapshots", "dim_station", "fct_station_daily", "fct_network_daily"]


def run_dbt(settings: Settings, raw_glob: str) -> None:
    import os

    from dbt.cli.main import dbtRunner

    from .config import DBT_DIR

    os.environ["DBT_DUCKDB_PATH"] = str(settings.warehouse)
    res = dbtRunner().invoke(
        [
            "build",
            "--project-dir",
            str(DBT_DIR),
            "--profiles-dir",
            str(DBT_DIR),
            "--vars",
            f"{{raw_glob: '{raw_glob}'}}",
            "--quiet",
        ]
    )
    if not res.success:
        raise RuntimeError("dbt build failed (a model or a dbt test failed)")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = Settings()
    p.add_argument("--source", type=Path, default=s.source_dir, help="folder of dublinbikes_YYYY-MM.csv")
    p.add_argument("--lake", type=Path, default=s.lake_dir)
    p.add_argument("--warehouse", type=Path, default=s.warehouse)
    p.add_argument("--runs", type=Path, default=s.runs_dir)
    p.add_argument("--engine", choices=["sql", "dbt"], default="sql")
    p.add_argument("--target", choices=["duckdb", "bigquery"], default="duckdb")
    p.add_argument("--expect-through", default="", help="e.g. 2023-12-31 23:59 to enforce source freshness")
    a = p.parse_args(argv)
    settings = Settings(source_dir=a.source, lake_dir=a.lake, warehouse=a.warehouse, runs_dir=a.runs)

    t0 = time.perf_counter()
    run_id = datetime.now().strftime("%Y%m%dT%H%M%S")
    settings.warehouse.parent.mkdir(parents=True, exist_ok=True)
    raw_glob = (settings.raw_dir / "*" / "*.parquet").as_posix()
    params = {
        "raw_glob": raw_glob,
        "min_poll_completeness": settings.min_poll_completeness,
        "freshness_max_lag_hours": settings.freshness_max_lag_hours,
        "expect_through": a.expect_through,
    }

    con = duckdb.connect(str(settings.warehouse))
    ingested = ingest(con, settings.source_dir, settings.raw_dir)
    if a.engine == "sql":
        run_models(con, params)
    else:
        con.close()  # dbt needs the DuckDB file to itself
        run_dbt(settings, raw_glob)
        con = duckdb.connect(str(settings.warehouse))
    export_staging(con, settings.staging_dir)
    checks = run_checks(con, params)
    failed = blocking_failures(checks)
    counts = {t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in TABLES}

    status = "FAILED" if failed else "PASSED"
    if not failed and a.target == "bigquery":
        from .bigquery import publish  # untested: needs a GCP project, see README

        publish(settings)
        status = "PASSED (published to BigQuery)"

    runtime = round(time.perf_counter() - t0, 2)
    con.execute("""CREATE TABLE IF NOT EXISTS meta.run_log (run_id VARCHAR, status VARCHAR,
                   engine VARCHAR, runtime_seconds DOUBLE, checks_passed INT, checks_total INT)""")
    con.execute(
        "INSERT INTO meta.run_log VALUES (?, ?, ?, ?, ?, ?)",
        [run_id, status, a.engine, runtime, sum(c.passed for c in checks), len(checks)],
    )
    con.close()

    report = {
        "run_id": run_id,
        "status": status,
        "engine": a.engine,
        "target": a.target,
        "runtime_seconds": runtime,
        "ingest": [vars(i) for i in ingested],
        "row_counts": counts,
        "checks": [c.to_dict() for c in checks],
    }
    md = write_report(settings.runs_dir, report)
    print(f"{status} in {runtime}s  ({sum(c.passed for c in checks)}/{len(checks)} checks passed)  -> {md}")
    for c in checks:
        if not c.passed:
            print(f"  {'FAIL' if c.severity == 'error' else 'WARN'} {c.name}: {c.violations} rows, e.g. {c.sample[:1]}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
