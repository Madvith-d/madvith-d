#!/usr/bin/env python3
"""Generate a Dune-themed contribution graph SVG from GitHub GraphQL data.

Usage:
  gh api graphql -f query='query { user(login: "madvith-d") { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }' > data.json
  python3 scripts/gen-contrib-graph.py data.json assets/contrib-graph.svg
"""
import json
import sys
import datetime

DARK = "#2B1D0E"
DARK2 = "#3A250D"
SAND = "#E0A94E"
SPICE = "#F0A824"
CREAM = "#FFE8B0"
TAN = "#CAA15F"
BROWN = "#6B4514"

# spice heat levels (0 = bare sand, 4 = maximum melange)
HEAT = ["#4a3018", "#8A5A1E", "#C08B36", SAND, SPICE]

CELL = 11
GAP = 2
LEFT = 34
TOP = 58
RIGHT = 24
LEGEND_H = 52

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def level(count, levels):
    for i, t in enumerate(levels):
        if count <= t:
            return i if count > 0 else 0
    return 4


def main(data_path, out_path):
    with open(data_path) as f:
        data = json.load(f)
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = cal["contributionCalendar"] if "contributionCalendar" in cal else cal["weeks"]
    if isinstance(weeks, dict):
        weeks = weeks["weeks"]
    total = cal["totalContributions"]

    n_weeks = len(weeks)
    width = LEFT + n_weeks * (CELL + GAP) + RIGHT
    height = TOP + 7 * (CELL + GAP) + LEGEND_H

    rects = []
    month_labels = []
    prev_month = None
    max_count = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=1) or 1
    # quartile thresholds on positive days
    positives = sorted(d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"] > 0)
    if positives:
        q = len(positives) // 4 or 1
        thresholds = [positives[q - 1], positives[2 * q - 1], positives[3 * q - 1]]
    else:
        thresholds = [1, 2, 3]

    best_day = max_count
    best_date = None
    for xi, week in enumerate(weeks):
        for day in week["contributionDays"]:
            y = day["date"]
            dt = datetime.date.fromisoformat(y)
            di = dt.weekday()  # Mon=0
            if di == 6 and day["contributionCount"] == 0:
                continue  # skip empty Sundays for a lighter dune
            count = day["contributionCount"]
            if count == best_day and best_date is None:
                best_date = y
            lvl = level(count, thresholds)
            x = LEFT + xi * (CELL + GAP)
            yy = TOP + di * (CELL + GAP)
            r = 2.5
            if count == max_count and max_count > 0:
                rects.append(f'<rect x="{x}" y="{yy}" width="{CELL}" height="{CELL}" rx="{r}" fill="{SPICE}" stroke="{CREAM}" stroke-width="1"><animate attributeName="opacity" values="1;0.55;1" dur="2.4s" repeatCount="indefinite"/></rect>')
            else:
                rects.append(f'<rect x="{x}" y="{yy}" width="{CELL}" height="{CELL}" rx="{r}" fill="{HEAT[lvl]}"/>')
            if dt.day <= 7 and prev_month != dt.month:
                prev_month = dt.month
                month_labels.append((x, MONTHS[dt.month - 1]))

    parts = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Contribution graph — {total} contributions in the last year">')
    parts.append(f'''<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
<stop offset="0%" stop-color="{DARK}"/><stop offset="100%" stop-color="{DARK2}"/>
</linearGradient>
</defs>''')
    parts.append(f'<rect width="{width}" height="{height}" rx="10" fill="url(#sky)"/>')
    parts.append(f'<rect x="3" y="3" width="{width-6}" height="{height-6}" rx="8" fill="none" stroke="{SAND}" stroke-width="1.5" opacity="0.8"/>')
    parts.append(f'<rect x="8" y="8" width="{width-16}" height="{height-16}" rx="6" fill="none" stroke="{TAN}" stroke-width="0.8" opacity="0.4"/>')

    # dune ridges behind the grid
    parts.append(f'<path d="M0 {height-26} C {width*0.2} {height-46}, {width*0.4} {height-10}, {width*0.6} {height-30} C {width*0.8} {height-46}, {width*0.9} {height-18}, {width} {height-24} L {width} {height} L 0 {height} Z" fill="{BROWN}" opacity="0.35"/>')

    # title
    parts.append(f'<text x="24" y="36" font-family="Georgia, serif" font-size="19" font-weight="bold" fill="{CREAM}" letter-spacing="3">SPICE HARVESTED</text>')
    parts.append(f'<text x="{width-24}" y="36" text-anchor="end" font-family="Georgia, serif" font-size="14" fill="{SPICE}">{total} melange-units this cycle</text>')

    # month labels
    for x, m in month_labels:
        parts.append(f'<text x="{x}" y="{TOP-6}" font-family="Georgia, serif" font-size="10" fill="{TAN}">{m}</text>')

    # day-of-week labels
    for di, label in [(0, "Mon"), (2, "Wed"), (4, "Fri"), (6, "Sun")]:
        yy = TOP + di * (CELL + GAP) + CELL - 2
        parts.append(f'<text x="16" y="{yy}" text-anchor="end" font-family="Georgia, serif" font-size="9.5" fill="{TAN}">{label}</text>')

    parts.extend(rects)

    # legend
    ly = TOP + 7 * (CELL + GAP) + 18
    parts.append(f'<text x="24" y="{ly+9}" font-family="Georgia, serif" font-size="10.5" font-style="italic" fill="{TAN}">bare sand</text>')
    for i in range(5):
        parts.append(f'<rect x="{88 + i*(CELL+3)}" y="{ly}" width="{CELL}" height="{CELL}" rx="2.5" fill="{HEAT[i]}"/>')
    parts.append(f'<text x="{88 + 5*(CELL+3) + 10}" y="{ly+9}" font-family="Georgia, serif" font-size="10.5" font-style="italic" fill="{TAN}">spice bloom</text>')
    if best_date:
        parts.append(f'<text x="{width-24}" y="{ly+9}" text-anchor="end" font-family="Georgia, serif" font-size="10.5" fill="{SPICE}">richest harvest: {best_date} ({max_count})</text>')

    parts.append("</svg>")

    with open(out_path, "w") as f:
        f.write("\n".join(parts))
    print(f"wrote {out_path}: {width}x{height}, {total} contributions")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
