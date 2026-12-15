"""Download the cited release, verify its bytes and export aggregate results."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import urllib.request
from zipfile import ZipFile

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
    # The same table drives the downloadable CSV and the chart.
    with (OUT / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def finish(metrics, title, subtitle, body):
    report = json.dumps(metrics, indent=2, sort_keys=True) + "\n"
    (OUT / "summary.json").write_text(report, encoding="utf-8")
    print(report)
    chart = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 400" role="img">
<title>{title}</title><desc>{subtitle}</desc>
<rect width="800" height="400" fill="#f4f7fc" rx="20"/>
<g font-family="Arial, sans-serif" fill="#16233f">
<text x="40" y="54" font-size="26" font-weight="bold">{title}</text>
<text x="40" y="86" font-size="17" fill="#51617c">{subtitle}</text>
{body}
</g></svg>"""
    (OUT / "chart.svg").write_text(chart + "\n", encoding="utf-8")


URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
SHA256 = "f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b"


def main():
    from openpyxl import load_workbook

    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE purchases(buyer INTEGER, day TEXT, PRIMARY KEY(buyer,day))")
    lines = kept = 0
    with archive() as z:
        book = load_workbook(io.BytesIO(z.read("Online Retail.xlsx")), read_only=True, data_only=True)
        for invoice, _, _, qty, when, price, buyer, _ in book.active.iter_rows(min_row=2, values_only=True):
            lines += 1
            # Positive paid purchases only. Do not infer an ID for guest orders.
            if not buyer or str(invoice).upper().startswith("C") or qty <= 0 or price <= 0:
                continue
            kept += 1
            db.execute("INSERT OR IGNORE INTO purchases VALUES (?,?)",
                       (int(buyer), when.date().isoformat()))
        book.close()
    assert lines == 541909
    end_day, unique_days = db.execute("SELECT MAX(day), COUNT(*) FROM purchases").fetchone()
    cohorts = [dict(row) for row in db.execute((ROOT / "cohorts.sql").read_text(), {"end_day": end_day})]
    export("cohorts", cohorts)
    metrics = []
    for days in (30, 60, 90):
        group = [r for r in cohorts if r["days"] == days]
        totals = {key: sum(r[key] for r in group)
                  for key in ("buyers", "observed_returns", "eligible", "eligible_returns")}
        assert all(0 <= r["eligible_returns"] <= r["eligible"] <= r["buyers"] for r in group)
        assert totals["buyers"] == db.execute("SELECT COUNT(DISTINCT buyer) FROM purchases").fetchone()[0]
        metrics.append(dict(days=days, **totals,
                            naive_pct=round(100 * totals["observed_returns"] / totals["buyers"], 2),
                            mature_pct=round(100 * totals["eligible_returns"] / totals["eligible"], 2)))
    export("windows", metrics)
    chart = ""
    for i, row in enumerate(metrics):
        x = 104 + 225 * i
        for j, (key, color) in enumerate([("naive_pct", "#93a4c4"), ("mature_pct", "#2853e3")]):
            v = row[key]
            h = round(v * 3.45)
            left = x + j * 74
            chart += f'<rect x="{left}" y="{321-h}" width="68" height="{h}" rx="5" fill="{color}"/>'
            chart += f'<text x="{left+34}" y="{311-h}" font-size="17" text-anchor="middle">{v:.1f}%</text>'
        chart += f'<text x="{x+71}" y="355" font-size="18" text-anchor="middle">{row["days"]} days</text>'
    chart += '<rect x="40" y="111" width="14" height="14" rx="3" fill="#93a4c4"/><text x="62" y="124" font-size="16">All buyers</text>'
    chart += '<rect x="210" y="111" width="14" height="14" rx="3" fill="#2853e3"/><text x="232" y="124" font-size="16">Full follow-up available</text>'
    finish(dict(source_lines=lines, qualifying_lines=kept, purchase_days=unique_days,
                last_purchase=end_day, windows=metrics),
           "How many buyers came back?",
           "Second purchase on a later date · share of identified buyers", chart)


if __name__ == "__main__":
    main()
