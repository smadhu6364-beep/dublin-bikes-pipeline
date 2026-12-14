import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "sample"


@pytest.fixture
def workspace(tmp_path):
    """A private copy of the sample CSVs plus empty lake/warehouse/runs folders."""
    src = tmp_path / "src"
    shutil.copytree(SAMPLE, src)
    return {"src": src, "lake": tmp_path / "lake", "wh": tmp_path / "wh.duckdb", "runs": tmp_path / "runs"}


def args(ws, *extra):
    return [
        "--source",
        str(ws["src"]),
        "--lake",
        str(ws["lake"]),
        "--warehouse",
        str(ws["wh"]),
        "--runs",
        str(ws["runs"]),
        *extra,
    ]


def append_rows(csv: Path, rows: list[str]) -> None:
    with open(csv, "a", encoding="utf-8", newline="") as f:
        for r in rows:
            f.write(r + "\n")
