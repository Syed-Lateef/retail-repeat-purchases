"""Download the cited release, verify its bytes and export aggregate results."""

import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import urllib.request
from zipfile import ZipFile

from figures import draw
from walkthrough import purchases, build_report

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
DATA = ROOT / "data" / "source.zip"


def archive():
    # Never silently analyse a different release or a partial download.
    if not DATA.exists():
        DATA.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(URL, timeout=180) as response:
            payload = response.read()
        if hashlib.sha256(payload).hexdigest() != SHA256:
            raise ValueError("Unexpected UCI release. Check the source and checksum.")
        DATA.write_bytes(payload)
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Invalid data/source.zip. Remove it and run again.")
    return ZipFile(DATA)


def export(name, rows):
    # Keep the public CSV and the portfolio snapshots in sync.
    with (OUT / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
SHA256 = "f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b"


def main():
    from openpyxl import load_workbook

    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    with archive() as z:
        book = load_workbook(
            io.BytesIO(z.read("Online Retail.xlsx")), read_only=True, data_only=True
        )
        try:
            counts = purchases(db, book.active.iter_rows(min_row=2, values_only=True))
        finally:
            book.close()
    lines, kept = sum(counts.values()), counts["kept"]
    assert lines == 541909
    end_day, unique_days = db.execute(
        "SELECT MAX(day), COUNT(*) FROM purchases"
    ).fetchone()
    cohorts = [
        dict(row)
        for row in db.execute((ROOT / "cohorts.sql").read_text(), {"end_day": end_day})
    ]
    export("cohorts", cohorts)
    metrics = []
    for days in (30, 60, 90):
        group = [r for r in cohorts if r["days"] == days]
        totals = {
            key: sum(r[key] for r in group)
            for key in ("buyers", "observed_returns", "eligible", "eligible_returns")
        }
        assert all(
            0 <= r["eligible_returns"] <= r["eligible"] <= r["buyers"] for r in group
        )
        assert (
            totals["buyers"]
            == db.execute("SELECT COUNT(DISTINCT buyer) FROM purchases").fetchone()[0]
        )
        metrics.append(
            dict(
                days=days,
                **totals,
                naive_pct=round(100 * totals["observed_returns"] / totals["buyers"], 2),
                mature_pct=round(
                    100 * totals["eligible_returns"] / totals["eligible"], 2
                ),
            )
        )
    export("windows", metrics)
    summary = dict(
        source_lines=lines,
        qualifying_lines=kept,
        purchase_days=unique_days,
        last_purchase=end_day,
        windows=metrics,
    )
    report, daily = build_report(
        db, date.fromisoformat(end_day), counts, metrics, cohorts
    )
    db.close()
    export("daily", daily)
    draw(OUT, summary, report)
    for name, data in (("summary", summary), ("walkthrough", report)):
        (OUT / f"{name}.json").write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
