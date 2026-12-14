"""Paths and settings. Everything can be overridden from the CLI (see run.py)."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
DBT_DIR = ROOT / "dbt"


@dataclass
class Settings:
    source_dir: Path = ROOT / "sample"            # folder of dublinbikes_YYYY-MM.csv files
    lake_dir: Path = ROOT / "data" / "lake"       # Parquet storage: raw/ and staging/
    warehouse: Path = ROOT / "data" / "warehouse.duckdb"
    runs_dir: Path = ROOT / "runs"                 # one JSON + Markdown report per run
    min_poll_completeness: float = 0.95            # share of expected 30-min polls that must exist
    freshness_max_lag_hours: float = 24.0          # latest poll must be this close to end of last day

    @property
    def raw_dir(self) -> Path:
        return self.lake_dir / "raw"

    @property
    def staging_dir(self) -> Path:
        return self.lake_dir / "staging"
