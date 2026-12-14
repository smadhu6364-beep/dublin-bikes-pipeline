"""Run log: writes runs/<run_id>.json and runs/<run_id>.md and appends to meta.run_log."""

import json
from pathlib import Path


def _verdict(c: dict) -> str:
    if c["passed"]:
        return "PASS"
    return "WARN" if c["severity"] == "warn" else "FAIL"


def write_report(runs_dir: Path, report: dict) -> Path:
    runs_dir.mkdir(parents=True, exist_ok=True)
    rid = report["run_id"]
    (runs_dir / f"{rid}.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    lines = [
        f"# Pipeline run {rid}",
        "",
        f"- Status: **{report['status']}**",
        f"- Engine: {report['engine']}  |  Target: {report['target']}",
        f"- Runtime: {report['runtime_seconds']} s",
        "",
        "## Ingest",
        "",
        "| Month | Action | Rows |",
        "|---|---|---|",
        *[f"| {i['month']} | {i['action']} | {i['rows']:,} |" for i in report["ingest"]],
        "",
        "## Row counts",
        "",
        "| Table | Rows |",
        "|---|---|",
        *[f"| {t} | {n:,} |" for t, n in report["row_counts"].items()],
        "",
        "## Quality checks",
        "",
        "| Check | Severity | Violations | Result |",
        "|---|---|---|---|",
        *[f"| {c['name']} | {c['severity']} | {c['violations']:,} | {_verdict(c)} |" for c in report["checks"]],
    ]
    md = runs_dir / f"{rid}.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (runs_dir / "latest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md
