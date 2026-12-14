"""Static checks on the SQL: every quality file declares a severity, BigQuery marts mirror DuckDB marts."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_quality_check_declares_severity():
    for f in (ROOT / "sql" / "quality").glob("*.sql"):
        assert "-- severity:" in f.read_text(encoding="utf-8"), f.name


def test_bigquery_has_a_version_of_every_mart():
    duck = {f.name for f in (ROOT / "sql" / "marts").glob("*.sql")}
    bq = {f.name for f in (ROOT / "sql" / "bigquery").glob("*.sql")}
    assert duck <= bq


def test_bigquery_sql_parses():
    """Syntax-only check with sqlglot's BigQuery dialect. This does NOT prove the SQL runs on BigQuery."""
    sqlglot = __import__("pytest").importorskip("sqlglot")
    for f in (ROOT / "sql" / "bigquery").glob("*.sql"):
        sql = f.read_text(encoding="utf-8").replace("{project}", "p").replace("{dataset}", "d")
        sqlglot.parse_one(sql, read="bigquery")
