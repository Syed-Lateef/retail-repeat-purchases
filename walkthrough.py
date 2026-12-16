"""Turn invoice lines into shopping days and explain who enters each rate."""

from collections import Counter
from datetime import date, timedelta
from itertools import groupby


def classify(invoice, qty, price, buyer):
    """Count each excluded line once, in the order shown in the report."""
    if not buyer:
        return "missing_id"
    if str(invoice).upper().startswith("C"):
        return "cancelled"
    if qty <= 0:
        return "nonpositive_quantity"
    if price <= 0:
        return "nonpositive_price"
    return "kept"


def purchases(db, rows):
    """Count all paid item lines, storing just one row per buyer and date."""
    db.execute(
        "CREATE TABLE purchases(buyer INTEGER, day TEXT, lines INTEGER, PRIMARY KEY(buyer,day))"
    )
    counts = Counter()
    for invoice, _, _, qty, when, price, buyer, _ in rows:
        reason = classify(invoice, qty, price, buyer)
        counts[reason] += 1
        if reason == "kept":
            db.execute(
                """INSERT INTO purchases VALUES (?,?,1)
                          ON CONFLICT(buyer,day) DO UPDATE SET lines=lines+1""",
                (int(buyer), when.date().isoformat()),
            )
    return counts


def buyer_paths(db, end_day):
    """Return a de-identified summary of each buyer's first two shopping dates."""
    rows = db.execute("SELECT buyer,day,lines FROM purchases ORDER BY buyer,day")
    for _, group in groupby(rows, key=lambda r: r[0]):
        _, start, lines = next(group)
        second = next(group, None)
        day1 = date.fromisoformat(start)
        yield dict(
            first=start,
            first_lines=lines,
            second=second[1] if second else None,
            second_lines=second[2] if second else 0,
            followup=(end_day - day1).days,
            gap=(date.fromisoformat(second[1]) - day1).days if second else None,
        )


def daily_counts(paths, days):
    """Follow the same buyers from day 1 to the end of the selected period."""
    eligible = [row for row in paths if row["followup"] >= days]
    gaps = Counter(row["gap"] for row in eligible)
    cumulative = 0
    for d in range(1, days + 1):
        cumulative += gaps[d]
        yield dict(
            window=days,
            day=d,
            buyers=len(eligible),
            new_repeats=gaps[d],
            repeat_buyers=cumulative,
            repeat_pct=round(100 * cumulative / len(eligible), 2),
        )


def examples(paths):
    """Choose real edge cases deliberately. No IDs or product details leave the script."""
    cases = [
        lambda p: p["gap"] == 45 and p["followup"] >= 90,
        lambda p: p["gap"] == 90 and p["followup"] >= 90,
        lambda p: p["gap"] == 91,
        lambda p: p["first"] == "2011-12-02" and p["gap"] is None,
        lambda p: p["followup"] < 30 and p["gap"] is not None,
    ]
    return [
        min(
            (p for p in paths if predicate(p)),
            key=lambda p: (abs(p["first_lines"] - 3), p["first"]),
        )
        for predicate in cases
    ]


def build_report(db, end_day, counts, metrics, cohorts):
    paths = list(buyer_paths(db, end_day))
    daily = []
    windows = []
    for m in metrics:
        days = m["days"]
        series = list(daily_counts(paths, days))
        # Independent reconciliation against the SQL month totals.
        if (
            len(paths),
            series[-1]["buyers"],
            series[-1]["repeat_buyers"],
            sum(p["gap"] is not None and p["gap"] <= days for p in paths),
        ) != (m["buyers"], m["eligible"], m["eligible_returns"], m["observed_returns"]):
            raise ValueError("Daily results do not match the SQL report")
        daily.extend(series)
        windows.append(
            dict(
                days=days,
                cutoff=(end_day - timedelta(days=days)).isoformat(),
                cumulative=[r["repeat_buyers"] for r in series],
                months=[
                    dict(
                        month=r["cohort"],
                        buyers=r["buyers"],
                        eligible=r["eligible"],
                        repeats=r["eligible_returns"],
                    )
                    for r in cohorts
                    if r["days"] == days
                ],
            )
        )
    report = dict(
        excluded={
            k: counts[k]
            for k in (
                "missing_id",
                "cancelled",
                "nonpositive_quantity",
                "nonpositive_price",
            )
        },
        examples=examples(paths),
        windows=windows,
    )
    return report, daily
