"""Rebuild readable, self-contained GitHub charts from the measured counts."""

from datetime import date
from html import escape

INK, MUTED, TEAL, TRACK = "#122d40", "#455e71", "#007360", "#dfe6ec"


def label(x, y, value, size=17, colour=INK, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{colour}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'


def box(x, y, w, h, colour, r=5):
    return (
        f'<rect x="{x}" y="{y}" width="{w:.2f}" height="{h}" rx="{r}" fill="{colour}"/>'
    )


def save(out, name, title, height, shapes):
    content = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {height}" font-family="Arial, sans-serif" role="img">',
        f"<title>{escape(title)}</title>",
        box(0, 0, 900, height, "#f5f8fa", 16),
        label(32, 44, title, 25, INK, 700),
    ]
    (out / f"{name}.svg").write_text(
        "\n".join([*content, *shapes, "</svg>", ""]), encoding="utf-8"
    )


def draw(out, summary, report):
    m = summary["windows"][-1]
    detail = report["windows"][-1]
    assert m["days"] == detail["days"] == 90
    total, full = m["buyers"], m["eligible"]
    seen, repeat = m["observed_returns"], m["eligible_returns"]
    shapes = [
        label(
            32,
            75,
            "Each grey track represents 100% of the group. The dark part shows who bought again.",
            17,
            MUTED,
        )
    ]
    for y, title, n, d, col in [
        (119, "All identified buyers, including late starters", seen, total, "#536a83"),
        (208, "Only buyers with 90 days of records available", repeat, full, TEAL),
    ]:
        shapes.extend(
            [
                label(32, y, title, 18, INK, 700),
                label(
                    868, y, f"{n:,} of {d:,}   ·   {100*n/d:.2f}%", 19, col, 700, "end"
                ),
                box(32, y + 13, 836, 23, TRACK),
                box(32, y + 13, 836 * n / d, 23, col),
            ]
        )
    save(out, "chart", "Who bought again within 90 days?", 275, shapes)

    cutoff = date.fromisoformat(detail["cutoff"]).strftime("%d %b %Y")
    shapes = [
        label(
            32,
            77,
            f"Was the first purchase on or before {cutoff}? The file ends on 9 Dec 2011.",
            18,
            MUTED,
        ),
        '<path d="M450 94V110H230V135M450 110H670V135M230 208V236H125V258M230 236H335V258" fill="none" stroke="#93a6b5" stroke-width="2"/>',
    ]
    for x, title, copy, bg, col in [
        (
            230,
            f"Yes · {full:,} buyers",
            "Check their next shopping day.",
            "#d9f3eb",
            TEAL,
        ),
        (670, f"No · {total-full:,} buyers", "Set the whole group aside.", TRACK, INK),
    ]:
        shapes.extend(
            [
                box(x - 198, 131, 396, 80, bg, 10),
                label(x, 164, title, 20, col, 700, "middle"),
                label(x, 190, copy, 16, INK, 400, "middle"),
            ]
        )
    for x, n, copy in [
        (125, repeat, "Repeated by day 90"),
        (335, full - repeat, "No repeat by day 90"),
    ]:
        shapes.extend(
            [
                box(x - 94, 256, 188, 76, "#fff", 9),
                label(x, 288, f"{n:,}", 23, TEAL, 700, "middle"),
                label(x, 314, copy, 16, INK, 400, "middle"),
            ]
        )
    shapes.extend(
        [
            label(472, 260, f"{seen-repeat:,} already bought again.", 18, INK, 700),
            label(
                472,
                289,
                f"For {total-full-seen+repeat:,} others, the answer is still unknown.",
                16,
                MUTED,
            ),
            label(
                32,
                385,
                f"90-day repeat rate     {repeat:,} ÷ {full:,} = {100*repeat/full:.2f}%",
                22,
                TEAL,
                700,
            ),
        ]
    )
    save(out, "rule", f"Who counts? Start with {total:,} buyers", 415, shapes)

    counts = [0, *detail["cumulative"]]
    shapes = [
        label(
            32,
            76,
            f"Follow the same {full:,} buyers. Each buyer counts once, on the first day they buy again.",
            17,
            MUTED,
        )
    ]
    for rate in range(0, 51, 10):
        y = 360 - rate * 5
        shapes.extend(
            [
                box(82, y, 740, 1, TRACK, 0),
                label(70, y + 6, f"{rate}%", 15, MUTED, 400, "end"),
            ]
        )
    points = [(82 + i * 740 / 90, 360 - n / full * 500) for i, n in enumerate(counts)]
    coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    shapes.append(
        f'<polyline points="{coords}" stroke="{TEAL}" stroke-width="4" fill="none"/>'
    )
    for day in (0, 30, 60, 90):
        x, y = points[day]
        shapes.extend(
            [
                label(x, 389, f"Day {day}", 16, MUTED, 400, "middle"),
                f'<circle cx="{x}" cy="{y}" r="6" fill="{TEAL}"/>',
            ]
        )
        if day:
            shapes.append(
                label(
                    x,
                    y - 16,
                    f"{counts[day]:,} · {100*counts[day]/full:.2f}%",
                    16,
                    TEAL,
                    700,
                    "middle",
                )
            )
    save(out, "repeat-curve", "How quickly did buyers come back?", 420, shapes)

    shapes = [
        label(
            32,
            76,
            "Grouped by first shopping month. Only buyers with 90 days available enter the rate.",
            17,
            MUTED,
        )
    ]
    for x, caption in [
        (32, "First seen"),
        (180, "Included / total"),
        (368, "Bought again within 90 days"),
        (705, "Repeat buyers"),
    ]:
        shapes.append(label(x, 119, caption, 16, INK, 700))
    for i, row in enumerate(detail["months"]):
        y = 158 + i * 35
        d, n = row["eligible"], row["repeats"]
        shapes.extend(
            [
                label(
                    32, y, date.fromisoformat(row["month"] + "-01").strftime("%b %Y")
                ),
                label(180, y, f'{d:,} / {row["buyers"]:,}'),
            ]
        )
        if d:
            shapes.extend(
                [
                    box(368, y - 14, 303, 16, TRACK),
                    box(368, y - 14, 303 * n / d, 16, TEAL),
                    label(705, y, f"{n:,}  ·  {100*n/d:.2f}%", 16, TEAL, 700),
                ]
            )
        else:
            shapes.append(label(368, y, "Too recent to measure", 16, MUTED))
    save(out, "months", "Why September is only partly included", 613, shapes)
