"""End-to-end and behaviour tests for ingest idempotency, transforms and the quality gate."""

import json

import duckdb
import pytest
from conftest import append_rows, args

from pipeline.run import main

JAN = "dublinbikes_2023-01.csv"
GOOD = "2,2023-01-03 23:59:59,2023-01-03 23:59:00,BLESSINGTON STREET,20,10,10,OPEN,Blessington Street,53.3568,-6.26814"


def latest_report(ws):
    files = sorted(ws["runs"].glob("*.json"))
    return json.loads(files[-1].read_text())


def q(ws, sql):
    con = duckdb.connect(str(ws["wh"]), read_only=True)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_sample_run_passes_and_writes_report(workspace):
    assert main(args(workspace)) == 0
    rep = latest_report(workspace)
    assert rep["status"] == "PASSED"
    assert rep["row_counts"]["stg_snapshots"] == 32_544
    assert all(c["passed"] for c in rep["checks"] if c["severity"] == "error")
    assert (workspace["runs"] / "latest.md").exists()
    assert len(list((workspace["lake"] / "raw").glob("month=*/data.parquet"))) == 2
    assert len(list((workspace["lake"] / "staging").glob("source_month=*/*.parquet"))) == 2


def test_rerun_is_idempotent(workspace):
    main(args(workspace))
    first = q(workspace, "SELECT count(*), sum(movements) FROM fct_station_daily")
    assert main(args(workspace)) == 0
    assert {i["action"] for i in latest_report(workspace)["ingest"]} == {"skipped"}
    assert q(workspace, "SELECT count(*), sum(movements) FROM fct_station_daily") == first
    assert q(workspace, "SELECT count(*) FROM meta.ingest_log") == [(2,)]


def test_changed_file_replaces_only_its_partition(workspace):
    main(args(workspace))
    append_rows(workspace["src"] / JAN, [GOOD])
    assert main(args(workspace)) == 0
    actions = {i["month"]: i["action"] for i in latest_report(workspace)["ingest"]}
    assert actions == {"2023-01": "replaced", "2023-02": "skipped"}
    assert latest_report(workspace)["row_counts"]["stg_snapshots"] == 32_545


def test_test_terminal_excluded_from_marts(workspace):
    # The operator test dock (always 100% full) appears in the real feed, e.g. Feb 2023.
    append_rows(
        workspace["src"] / JAN,
        ['507,2023-01-03 23:59:59,2023-01-03 23:59:00,ORIEL STREET TEST TERMINAL,1,0,1,OPEN,"JCDecaux, Oriel St",53.35,-6.24'],
    )
    assert main(args(workspace)) == 0
    assert q(workspace, "SELECT is_test_station FROM dim_station WHERE station_id = 507") == [(True,)]
    assert q(workspace, "SELECT count(*) FROM fct_station_daily WHERE station_id = 507") == [(0,)]


def test_movements_are_non_negative_and_rates_bounded(workspace):
    main(args(workspace))
    assert q(workspace, "SELECT count(*) FROM fct_station_daily WHERE movements < 0") == [(0,)]
    assert q(
        workspace,
        """SELECT count(*) FROM fct_network_daily
                            WHERE pct_open_polls_empty NOT BETWEEN 0 AND 100
                               OR pct_all_polls_healthy NOT BETWEEN 0 AND 100""",
    ) == [(0,)]


@pytest.mark.parametrize(
    "bad_row, check",
    [
        # bikes (30) + free (10) > 20 docks
        ("2,2023-01-03 23:59:59,2023-01-03 23:59:00,BLESSINGTON STREET,20,10,30,OPEN,x,53.3,-6.2", "capacity_bound"),
        # status not OPEN/CLOSED
        ("2,2023-01-03 23:59:59,2023-01-03 23:59:00,BLESSINGTON STREET,20,10,10,BROKEN,x,53.3,-6.2", "valid_status"),
        # blank bikes field -> NULL
        ("2,2023-01-03 23:59:59,2023-01-03 23:59:00,BLESSINGTON STREET,20,10,,OPEN,x,53.3,-6.2", "not_null_keys"),
    ],
)
def test_quality_gate_fails_the_run(workspace, bad_row, check):
    append_rows(workspace["src"] / JAN, [bad_row])
    assert main(args(workspace)) == 1
    rep = latest_report(workspace)
    assert rep["status"] == "FAILED"
    failed = {c["name"] for c in rep["checks"] if not c["passed"]}
    assert check in failed


def test_exact_duplicate_only_warns(workspace):
    line = (workspace["src"] / JAN).read_text(encoding="utf-8").splitlines()[1]
    append_rows(workspace["src"] / JAN, [line])
    assert main(args(workspace)) == 0  # staging de-duplicates, so the run continues
    checks = {c["name"]: c for c in latest_report(workspace)["checks"]}
    assert not checks["raw_exact_duplicates"]["passed"]
    assert checks["unique_station_poll"]["passed"]


def test_missing_polls_fail_completeness(workspace):
    csv = workspace["src"] / JAN
    lines = csv.read_text(encoding="utf-8").splitlines()
    # keep all 3 calendar days but drop every 2nd row -> ~50% of expected polls
    kept = [lines[0]] + lines[1::2]
    csv.write_text("\n".join(kept) + "\n", encoding="utf-8")
    assert main(args(workspace)) == 1
    assert "poll_completeness" in {c["name"] for c in latest_report(workspace)["checks"] if not c["passed"]}


def test_source_freshness_enforced_when_asked(workspace):
    assert main(args(workspace, "--expect-through", "2023-12-31 23:59:59")) == 1
    assert main(args(workspace, "--expect-through", "2023-02-03 23:59:59")) == 0


def test_schema_drift_is_rejected(workspace):
    csv = workspace["src"] / JAN
    text = csv.read_text(encoding="utf-8").replace("AVAILABLE_BIKES,", "BIKES,", 1)
    csv.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="unexpected columns"):
        main(args(workspace))
