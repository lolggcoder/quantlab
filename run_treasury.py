"""Compare Treasury auction results with bondlab's semiannual model."""
import argparse
import json
from pathlib import Path
import sys
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bondlab.pricing import bond_price
from bondlab.ytm import yield_to_maturity

URL = "https://www.treasurydirect.gov/TA_WS/securities/search?format=json&type=Note"

from datetime import date, timedelta
import webbrowser

ROOT = Path(__file__).resolve().parents[1]


def history(download):
    if download:
        with urlopen(URL, timeout=30) as response:
            rows = json.load(response)
    else:
        rows = json.loads((ROOT / "scripts/auctions.json").read_text())
    notes = {n: [] for n in (2, 3, 5, 7, 10)}
    for row in sorted(rows, key=lambda r: r.get("issueDate") or ""):
        term = row.get("securityTerm")
        if term not in {"2-Year", "3-Year", "5-Year", "7-Year", "10-Year"}:
            continue
        # Restrict to regular, newly issued fixed-rate notes.
        if (row.get("reopening") != "No" or row.get("inflationProtected") != "No"
                or row.get("floatingRate") != "No"
                or not row.get("issueDate") or not row.get("datedDate")
                or not all(row.get(k) for k in ("interestRate", "highYield", "highPrice"))):
            continue

        notes[int(term.split("-")[0])].append(row)
    if not any(notes.values()):
        raise ValueError("No eligible auction results returned")
    return notes


def chart(notes):
    end = max(date.fromisoformat(rows[-1]["issueDate"][:10]) for rows in notes.values() if rows)
    start = end - timedelta(days=730)
    series = {n: [(date.fromisoformat(r["issueDate"][:10]), float(r["highYield"]))
                  for r in rows if r["issueDate"][:10] >= start.isoformat()]
              for n, rows in notes.items()}
    values = [v for points in series.values() for _, v in points]
    low, high = min(values) - .08, max(values) + .08

    def x(day):
        return 78 + (day - start).days / 730 * 884

    def y(value):
        return 384 - (value - low) / (high - low) * 350

    grid, lines, buttons = [], [], []
    for i in range(6):
        value = low + (high - low) * i / 5
        grid.append(f'<path d="M78 {y(value)}h884" stroke="#dce5ed"/>'
                    f'<text x="64" y="{y(value)+5}" text-anchor="end">{value:.2f}%</text>')
    for i in range(9):
        day = start + timedelta(days=round(730*i/8))
        grid.append(f'<text x="{x(day)}" y="417" text-anchor="middle">{day:%b %y}</text>')
    colors = ["#1462cc", "#bc5314", "#00836d", "#8242bb", "#bc305e"]
    for (term, points), color in zip(series.items(), colors):
        if not points:
            continue
        coords = " ".join(f"{x(d):.2f},{y(v):.2f}" for d, v in points)
        lines.append(f'<g id="t{term}" fill="{color}"><polyline points="{coords}" '
                     f'fill="none" stroke="{color}" stroke-width="2.6"/>')
        for d, v in points:
            lines.append(f'<circle cx="{x(d)}" cy="{y(v)}" r="4"><title>'
                         f'{term}Y | {d} | {v:.3f}%</title></circle>')
        lines.append("</g>")
        last, rate = points[-1]
        change = (rate - points[0][1]) * 100
        buttons.append(f'<button style="--c:{color}" data-line="t{term}" aria-pressed="true">'
                       f'{term}Y &nbsp; {last:%d %b %Y}<strong>{rate:.3f}%</strong>'
                       f'{change:+.1f} bp</button>')
    template = (ROOT / "scripts/chart.html").read_text(encoding="utf8")
    page = template.replace("<!--buttons-->", "".join(buttons)).replace(
        "<!--plot-->", "".join(grid + lines))
    path = ROOT / "treasury.html"
    path.write_text(page, encoding="utf8")
    print(path)
    return path


def report(rows):
    print("US Treasury notes | Prices per $100 face value")
    print("Issue date  CUSIP      Term   Coupon    Yield    Implied YTM    Auction $     Model $")
    for row in rows:
        years = int(row["securityTerm"].split("-")[0])
        coupon = float(row["interestRate"]) / 100
        rate = float(row["highYield"]) / 100
        price = float(row["highPrice"])
        model = bond_price(100, coupon, years, rate, 2)
        implied = yield_to_maturity(price, 100, coupon, years, 2)
        print(f"{row['issueDate'][:10]}  {row['cusip']}  {years:2}y  {coupon:7.3%}  "
              f"{rate:7.3%}  {implied:11.3%}  {price:11.6f}  {model:11.6f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latest", action="store_true", help="Fetch auctions from TreasuryDirect")
    parser.add_argument("--no-open", action="store_true", help="Save chart without launching browser")
    args = parser.parse_args()
    try:
        notes = history(args.latest)
        print("TreasuryDirect download" if args.latest else "Saved TreasuryDirect history")
        print("Pricing check | Latest issue per maturity with no settlement adjustment")
        eligible = [[r for r in rows if r["datedDate"] == r["issueDate"]] for rows in notes.values()]
        report([rows[-1] for rows in eligible if rows])
        path = chart(notes)
        if not args.no_open:
            webbrowser.open(path.as_uri())
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Unable to process auction data ({error}). Run without --latest for the saved history.")
