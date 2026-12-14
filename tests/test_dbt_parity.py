"""The dbt engine and the plain-SQL engine must build identical marts from the same raw data."""

import duckdb
import pytest
from conftest import args

from pipeline.run import main

pytest.importorskip("dbt.cli.main")

SIG = "SELECT count(*), sum(movements), sum(polls), sum(empty_polls), sum(full_polls) FROM fct_station_daily"


def signature(wh):
    con = duckdb.connect(str(wh))  # same config as dbt-duckdb, which can keep its connection open in-process
    try:
        return con.execute(SIG).fetchone(), con.execute("SELECT count(*) FROM dim_station").fetchone()
    finally:
        con.close()


def test_dbt_and_sql_engines_agree(workspace, tmp_path):
    assert main(args(workspace)) == 0
    sql_sig = signature(workspace["wh"])
    ws2 = dict(workspace, wh=tmp_path / "wh_dbt.duckdb", lake=tmp_path / "lake_dbt", runs=tmp_path / "runs_dbt")
    assert main(args(ws2, "--engine", "dbt")) == 0
    assert signature(ws2["wh"]) == sql_sig
