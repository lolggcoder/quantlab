"""Stress an equal-face portfolio of hypothetical newly issued Treasury notes."""
import argparse
import math
import json
import webbrowser
from pathlib import Path
from datetime import date

from run_treasury import history
from bondlab.pricing import bond_price


def risk(face, years, coupon, yield_rate, shock_bp):
    """Return value, modified duration, convexity, DV01 and full repricing P&L."""
    def value(shift):
        return bond_price(face, coupon, years, yield_rate + shift, 2)

    h = 0.0001
    base, down, up = value(0), value(-h), value(h)
    dv01 = (down - up) / 2
    duration = dv01 / (base * h)
    convexity = (down + up - 2 * base) / (base * h**2)
    return base, duration, convexity, dv01, value(shock_bp * h) - base


def dashboard(positions, curves, shocks, selected, total, duration, convexity, dv01):
    pnl = [sum(changes) for changes in zip(*curves)]
    linear = [-dv01 * bp for bp in shocks]
    estimates = [v + .5 * convexity * (bp / 10000)**2 for v, bp in zip(linear, shocks)]
    scale = max(map(abs, pnl + linear)) or 1
    extent = shocks[-1]
    def x(bp):
        return 350 + 265 * bp / extent

    def y(amount):
        return 150 - 124 * amount / scale

    plot = []
    for fraction in (-1, -.5, 0, .5, 1):
        amount, bp = scale * fraction, extent * fraction
        color = "#9baebf" if not fraction else "#e4ebef"
        plot.append(f'<path stroke="{color}" d="M85 {y(amount)}h530 M{x(bp)} 26v248"/>'
                    f'<text x="76" y="{y(amount)+4}" text-anchor="end">{amount:,.0f}</text>'
                    f'<text x="{x(bp)}" y="298" text-anchor="middle">{bp:g}</text>')
    for values, style in [(linear, 'stroke="#da7919" stroke-dasharray="6 4"'),
                          (pnl, 'stroke="#007e78"')]:
        points = " ".join(f"{x(b):.2f},{y(v):.2f}" for b, v in zip(shocks, values))
        plot.append(f'<polyline points="{points}" {style} fill="none" stroke-width="3"/>')
    bars, rows = [], []
    top = max(positions, key=lambda p: p[3][3])
    for years, day, rate, (value, dur, conv, delta, change) in positions:
        bars.append(f'<div class="bar">{years}Y <i><b style="width:{delta/top[3][3]:.3%}"></b></i>'
                    f'<span>${delta:.2f}</span></div>')
        rows.append(f'<tr><th>{years}Y</th><td>{date.fromisoformat(day)}</td><td>{rate:.3%}</td>'
                    f'<td>${value:,.2f}</td><td>{dur:.3f}</td><td>{conv:.3f}</td>'
                    f'<td>{delta/dv01:.1%}</td><td class="change">{change:+,.2f}</td></tr>')
    data = dict(bp=shocks, pnl=pnl, linear=linear, estimates=estimates, curves=curves,
                x=list(map(x, shocks)), y=list(map(y, pnl)), total=total)
    template = Path(__file__).with_name("risk.html")
    page = template.read_text(encoding="utf8")
    fields = dict(plot="".join(plot), bars="".join(bars), rows="".join(rows),
                  data=json.dumps(data, allow_nan=False), index=shocks.index(selected),
                  last=len(shocks)-1, total=f"{total:,.2f}", dv01=f"{dv01:.2f}",
                  duration=f"{duration/total:.3f}", convexity=f"{convexity/total:.3f}",
                  top=top[0], share=f"{top[3][3]/dv01:.1%}")
    for key, value in fields.items():
        page = page.replace("{{" + key + "}}", str(value))
    path = template.resolve().parents[1] / "portfolio_risk.html"
    path.write_text(page, encoding="utf8")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--face", type=float, default=10000, help="USD face amount per maturity")
    parser.add_argument("--shock", type=float, default=100, help="Parallel yield move in basis points")
    parser.add_argument("--latest", action="store_true", help="Download fresh TreasuryDirect history")
    parser.add_argument("--no-open", action="store_true", help="Save dashboard without opening it")
    args = parser.parse_args()
    if not math.isfinite(args.face) or args.face <= 0 or not math.isfinite(args.shock):
        parser.error("Use a positive face amount and a finite shock.")
    positions = []
    curves = []
    extent = max(300, math.ceil(abs(args.shock)/100)*100)
    shocks = sorted({i * extent / 60 for i in range(-60, 61)} | {args.shock})
    try:
        for years, rows in history(args.latest).items():
            if not rows:
                raise ValueError(f"No data for {years}Y")
            row = rows[-1]
            rate = float(row["highYield"]) / 100
            coupon = float(row["interestRate"]) / 100
            metrics = risk(args.face, years, coupon, rate, args.shock)
            curves.append([bond_price(args.face, coupon, years, rate + bp/10000, 2)
                           - metrics[0] for bp in shocks])
            positions.append((years, row["issueDate"][:10], rate, metrics))
    except (OSError, ValueError, KeyError, ArithmeticError) as error:
        parser.error(str(error))

    print(f"USD {args.face:,.2f} face per note | Yield shock {args.shock:+g} bp")
    print("Illustrative full-term notes using each maturity's latest auction inputs.")
    print("Term  Issue date    Yield         Value   Mod dur   Convexity      DV01     Shock P&L")
    total = dv01 = pnl = weighted_duration = weighted_convexity = 0.0
    for years, date, rate, (value, duration, convexity, delta, change) in positions:
        print(f"{years:2}Y   {date}  {rate:7.3%} {value:13,.2f} {duration:9.3f}"
              f" {convexity:11.3f} {delta:9,.2f} {change:+13,.2f}")
        total += value
        weighted_duration += duration * value
        weighted_convexity += convexity * value
        dv01 += delta
        pnl += change
    print(f"Portfolio               {total:13,.2f} {weighted_duration/total:9.3f}"
          f" {weighted_convexity/total:11.3f} {dv01:9,.2f} {pnl:+13,.2f}")
    shift = args.shock / 10000
    estimate = -weighted_duration * shift + 0.5 * weighted_convexity * shift**2
    print(f"Duration + convexity P&L estimate: ${estimate:+,.2f}")
    print(f"Full repricing P&L: ${pnl:+,.2f} ({pnl/total:+.2%})")
    path = dashboard(positions, curves, shocks, args.shock, total, weighted_duration,
                     weighted_convexity, dv01)
    print(f"Dashboard saved to {path}")
    if not args.no_open:
        webbrowser.open(path.as_uri())


if __name__ == "__main__":
    main()
