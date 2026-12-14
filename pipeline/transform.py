"""Step 2 - Transform with plain SQL models (the default engine; dbt is the alternative).

Runs sql/staging/*.sql then sql/marts/*.sql in file-name order inside the DuckDB warehouse,
then exports staging to month-partitioned Parquet (<lake>/staging/source_month=YYYY-MM/).
"""

import shutil
from pathlib import Path

import duckdb

from .config import SQL_DIR


def render(sql: str, params: dict) -> str:
    for k, v in params.items():
        sql = sql.replace("{" + k + "}", str(v))
    return sql


def run_models(con: duckdb.DuckDBPyConnection, params: dict, layers=("staging", "marts")) -> list[str]:
    ran = []
    for layer in layers:
        for f in sorted((SQL_DIR / layer).glob("*.sql")):
            con.execute(render(f.read_text(encoding="utf-8"), params))
            ran.append(f"{layer}/{f.name}")
    return ran


def export_staging(con: duckdb.DuckDBPyConnection, staging_dir: Path) -> None:
    if staging_dir.exists():
        shutil.rmtree(staging_dir)  # staging is fully derived from raw, so rebuild it
    staging_dir.mkdir(parents=True)
    con.execute(f"""COPY stg_snapshots TO '{staging_dir.as_posix()}'
                    (FORMAT parquet, PARTITION_BY (source_month), COMPRESSION zstd)""")
