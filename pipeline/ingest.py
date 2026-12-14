"""Step 1 - Extract/Load: copy each monthly CSV into a Parquet partition, idempotently.

Layout:  <lake>/raw/month=YYYY-MM/data.parquet
Ledger:  meta.ingest_log in the warehouse (month, file SHA-256, row count, loaded_at)

Re-running with the same files does nothing. A changed file (new SHA-256) replaces only
its own month partition. Columns are kept as text exactly as published; typing happens in staging.
"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import duckdb

FILE_RE = re.compile(r"dublinbikes_(\d{4}-\d{2})\.csv$")
EXPECTED_COLUMNS = [
    "STATION ID",
    "TIME",
    "LAST UPDATED",
    "NAME",
    "BIKE_STANDS",
    "AVAILABLE_BIKE_STANDS",
    "AVAILABLE_BIKES",
    "STATUS",
    "ADDRESS",
    "LATITUDE",
    "LONGITUDE",
]


@dataclass
class IngestResult:
    month: str
    action: str  # "loaded", "replaced" or "skipped"
    rows: int


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_meta(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS meta")
    con.execute("""
        CREATE TABLE IF NOT EXISTS meta.ingest_log (
            month VARCHAR PRIMARY KEY, source_file VARCHAR, sha256 VARCHAR,
            rows BIGINT, loaded_at TIMESTAMP)""")


def ingest(con: duckdb.DuckDBPyConnection, source_dir: Path, raw_dir: Path) -> list[IngestResult]:
    ensure_meta(con)
    files = sorted(p for p in Path(source_dir).glob("dublinbikes_*.csv") if FILE_RE.search(p.name))
    if not files:
        raise FileNotFoundError(f"no dublinbikes_YYYY-MM.csv files in {source_dir}")
    results = []
    for path in files:
        month = FILE_RE.search(path.name).group(1)
        digest = sha256(path)
        prev = con.execute("SELECT sha256 FROM meta.ingest_log WHERE month = ?", [month]).fetchone()
        out = raw_dir / f"month={month}" / "data.parquet"
        if prev and prev[0] == digest and out.exists():
            n = con.execute("SELECT rows FROM meta.ingest_log WHERE month = ?", [month]).fetchone()[0]
            results.append(IngestResult(month, "skipped", n))
            continue
        src = path.as_posix()
        cols = [
            r[0]
            for r in con.execute(
                f"DESCRIBE SELECT * FROM read_csv('{src}', header=true, all_varchar=true, quote='\"')"
            ).fetchall()
        ]
        if cols != EXPECTED_COLUMNS:
            raise ValueError(f"{path.name}: unexpected columns {cols}")
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        con.execute(f"""
            COPY (SELECT *, '{path.name}' AS _source_file, now()::TIMESTAMP AS _ingested_at
                  FROM read_csv('{src}', header=true, all_varchar=true, quote='"'))
            TO '{tmp.as_posix()}' (FORMAT parquet, COMPRESSION zstd)""")
        tmp.replace(out)  # atomic swap: a crash never leaves a half-written partition
        n = con.execute(f"SELECT count(*) FROM read_parquet('{out.as_posix()}')").fetchone()[0]
        con.execute("DELETE FROM meta.ingest_log WHERE month = ?", [month])
        con.execute("INSERT INTO meta.ingest_log VALUES (?, ?, ?, ?, now()::TIMESTAMP)", [month, path.name, digest, n])
        results.append(IngestResult(month, "replaced" if prev else "loaded", n))
    return results
