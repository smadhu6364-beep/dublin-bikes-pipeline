"""Step 3 - Data-quality gate. Each file in sql/quality/ is an assertion that returns the
rows that VIOLATE it (zero rows = pass). The header line `-- severity: error|warn` decides
whether a failure stops the pipeline."""

import re
from dataclasses import asdict, dataclass

import duckdb

from .config import SQL_DIR
from .transform import render

SEVERITY_RE = re.compile(r"--\s*severity:\s*(error|warn)")


@dataclass
class CheckResult:
    name: str
    severity: str
    violations: int
    passed: bool
    sample: list

    def to_dict(self) -> dict:
        return asdict(self)


def run_checks(con: duckdb.DuckDBPyConnection, params: dict) -> list[CheckResult]:
    results = []
    for f in sorted((SQL_DIR / "quality").glob("*.sql")):
        text = f.read_text(encoding="utf-8")
        m = SEVERITY_RE.search(text)
        severity = m.group(1) if m else "error"
        sql = render(text, params)
        n = con.execute(f"SELECT count(*) FROM ({sql}) q").fetchone()[0]
        sample = [list(map(str, r)) for r in con.execute(f"SELECT * FROM ({sql}) q LIMIT 3").fetchall()]
        results.append(CheckResult(f.stem, severity, n, n == 0, sample))
    return results


def blocking_failures(results: list[CheckResult]) -> list[CheckResult]:
    return [r for r in results if not r.passed and r.severity == "error"]
