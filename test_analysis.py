"""Check the counting rules without downloading the workbook."""

import csv
import json
import sqlite3
import unittest
from datetime import date, datetime, timedelta

from analyse import OUT, ROOT
from walkthrough import purchases, buyer_paths, daily_counts


class TestCounting(unittest.TestCase):
    def test_shopping_dates(self):
        # A day-90 repeat, a day-91 repeat, and a recent buyer who came back quickly.
        start = datetime(2011, 9, 9)

        def line(buyer, offset, invoice="1", qty=1, price=2):
            return (
                invoice,
                "",
                "",
                qty,
                start + timedelta(days=offset),
                price,
                buyer,
                "",
            )

        rows = [
            line(1, 1),
            line(1, 1, "2"),
            line(1, 91),
            line(2, 0),
            line(2, 91),
            line(3, 85),
            line(3, 87),
            line(None, 0, "C100"),
            line(2, 15, "C101"),
            line(2, 4, qty=-1),
            line(4, 10, price=0),
        ]
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        counts = purchases(db, rows)
        self.assertEqual(
            counts,
            dict(
                kept=7,
                missing_id=1,
                cancelled=1,
                nonpositive_quantity=1,
                nonpositive_price=1,
            ),
        )
        end = date(2011, 12, 9)
        paths = list(buyer_paths(db, end))
        self.assertEqual([p["gap"] for p in paths], [90, 91, 2])
        self.assertEqual(paths[0]["first_lines"], 2)
        daily = list(daily_counts(paths, 90))
        self.assertEqual([r["repeat_buyers"] for r in daily], [0] * 89 + [1])
        result = db.execute(
            (ROOT / "cohorts.sql").read_text(), {"end_day": end.isoformat()}
        )
        self.assertEqual(
            [tuple(r) for r in result if r[1] == 90],
            [("2011-09", 90, 2, 1, 2, 1), ("2011-12", 90, 1, 1, 0, 0)],
        )

    def test_published_results(self):
        summary = json.loads((OUT / "summary.json").read_text())
        report = json.loads((OUT / "walkthrough.json").read_text())
        self.assertEqual(
            sum(report["excluded"].values()) + summary["qualifying_lines"],
            summary["source_lines"],
        )
        with (OUT / "daily.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 180)
        for metric, detail, expected in zip(
            summary["windows"],
            report["windows"],
            [(30, 4086, 778), (60, 3741, 1314), (90, 3370, 1533)],
            strict=True,
        ):
            n = metric["days"]
            self.assertEqual(
                (n, metric["eligible"], metric["eligible_returns"]), expected
            )
            self.assertEqual(detail["days"], n)
            self.assertEqual(
                date.fromisoformat(detail["cutoff"]) + timedelta(days=n),
                date.fromisoformat(summary["last_purchase"]),
            )
            for field, total in (
                ("buyers", "buyers"),
                ("eligible", "eligible"),
                ("repeats", "eligible_returns"),
            ):
                self.assertEqual(sum(m[field] for m in detail["months"]), metric[total])
            series = [r for r in rows if int(r["window"]) == n]
            count = 0
            for day, (row, cumulative) in enumerate(
                zip(series, detail["cumulative"], strict=True), 1
            ):
                count += int(row["new_repeats"])
                self.assertEqual(
                    (int(row["day"]), int(row["buyers"]), int(row["repeat_buyers"])),
                    (day, metric["eligible"], count),
                )
                self.assertEqual(count, cumulative)
            self.assertEqual(count, metric["eligible_returns"])
        self.assertEqual([p["gap"] for p in report["examples"]], [45, 90, 91, None, 6])
        self.assertEqual(report["examples"][3]["followup"], 7)
