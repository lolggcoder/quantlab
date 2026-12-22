"""Refresh the standalone portfolio dashboard using daily USD adjusted closes."""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def prices(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=20y&interval=1d"
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as response:
        data = json.load(response)["chart"]["result"][0]
    if data["meta"]["currency"] != "USD":
        raise ValueError(f"{symbol} must be USD quoted")
    result = {}
    current = datetime.now(timezone.utc).strftime("%Y-%m")
    for stamp, close in zip(data["timestamp"], data["indicators"]["adjclose"][0]["adjclose"]):
        day = datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()
        if day[:7] < current and close and close > 0:
            result[day[:7]] = (day, round(close, 6))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbols", nargs="*", default="GOOGL MU SNDK CRWV ANT BE SPCX AMZN COST JNJ BND IAU NVDA MSFT".split())
    args = parser.parse_args()
    symbols = list(dict.fromkeys(["^SP500TR"] + [s.upper() for s in args.symbols]))
    if not 3 <= len(symbols) <= 15 or not all(re.fullmatch("[A-Z][A-Z0-9.-]{0,11}", s) for s in symbols[1:]):
        parser.error("Supply 2 to 14 USD tickers besides ^SP500TR")
    data = {}
    for s in symbols:
        print("Downloading", s, flush=True)
        data[s] = prices(s)
        if not data[s]:
            raise ValueError(f"No prices for {s}")
        print(s, min(data[s]), max(data[s]), flush=True)
    months = sorted(data["^SP500TR"])
    series = []
    for m in reversed(months):
        day = data["^SP500TR"][m][0]
        series.append([m] + [d[m][1] if m in d and d[m][0] == day else None for d in data.values()])
    series.reverse()
    if len(series) < 62:
        raise ValueError("Need at least 62 common month ends. Try longer-lived tickers.")
    for a, b in zip(series, series[1:]):
        if int(b[0][:4])*12 + int(b[0][-2:]) - int(a[0][:4])*12 - int(a[0][-2:]) != 1:
            raise ValueError("Missing month")
    with urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=FEDFUNDS", timeout=30) as response:
        lines = response.read().decode().splitlines()[1:]
    rates = {line[:7]: float(line.split(",")[1]) for line in lines if line.split(",")[1] not in ("", ".")}
    payload = json.dumps(dict(symbols=symbols, series=series, fed=[rates.get(m) for m in months]), allow_nan=False)
    template = ROOT / "scripts/portfolio_template.html"
    (ROOT / "scripts/portfolio_data.json").write_text(payload, encoding="utf8")
    print(series[0], series[-1])
    if template.exists():
        page = template.read_text(encoding="utf-8-sig").replace("__DATA__", payload)
        (ROOT / "portfolio_lab.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    main()
