# Bond Pricing & Interest-Rate Risk Lab

Price plain fixed-rate bonds, solve for yield to maturity and measure
interest-rate risk. All data is synthetic.

## Layout

    src/bondlab/pricing.py    Stage 1: price from yield
    src/bondlab/ytm.py        Stage 2: yield from price (bisection)
    src/bondlab/risk.py       Stage 3: duration, convexity, DV01, shocks
    src/bondlab/plotting.py   Stage 4: charts only, no pricing logic
    scripts/run_example.py    Stage 4: chart and shock table
    tests/                    pytest suite

## Setup

    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -e ".[dev]"
    pytest

## Assumptions

- Settlement is on a coupon date, so there is no accrued interest.
- The payment schedule is regular: years x frequency is a whole number.
- One flat yield discounts every cash flow.
- The yield is a nominal annual rate compounded at the coupon frequency
  (1 or 2 times a year).
- Rates are decimals (5% = 0.05).
- No default risk, tax, fees, day counts or holiday adjustments.

## Formulas

F face, c annual coupon rate, y annual yield, m coupons per year,
T years, N = mT periods, coupon C = Fc/m, t_k = k/m.

### Price

    PV_k = CF_k / (1 + y/m)^k       CF_k = C, plus F when k = N
    P    = sum of PV_k for k = 1..N

### Yield to maturity

Solve f(y) = P(y) - market price = 0.

All cash flows are non-negative and the final one is positive, so P(y) is
continuous and strictly decreasing for y > -m. There is at most one root.
If f(low) > 0 > f(high), the intermediate value theorem puts it between them.
Bisection halves that interval each step, keeping the half where the sign
changes, so after n steps its width is (high - low) / 2^n.

### Risk (Stage 3)

    Macaulay duration   D_mac = sum(t_k * PV_k) / P                  (years)
    Modified duration   D     = D_mac / (1 + y/m)  = -(1/P) dP/dy
    Convexity           X     = sum(PV_k * k(k+1) / m^2)
                                / (P * (1 + y/m)^2)  = (1/P) d2P/dy2
    DV01                      = D * P * 0.0001

**DV01 sign convention:** DV01 is positive for a long bond position. It is
the approximate loss, in pounds on the stated face value, when the yield
rises by 1 basis point.

For a yield shock dy (100 bp = 0.01):

    exact               P(y + dy) - P(y)
    duration only       -D * P * dy
    plus convexity      -D * P * dy + 0.5 * X * P * dy^2
    error               estimate - exact

## Results

One chart and two findings will be added in Stage 4, from real output.

## Portfolio optimisation and backtesting

Open `portfolio_lab.html` directly in a browser. The market snapshot and charts work offline.
The default universe includes twelve individual companies, broad US bonds, gold and the S&P 500 total return index. The effective federal funds rate is displayed separately. Select at least two investments, a backtest period and an allocation rule. The first
return month requires the estimation window plus two earlier price observations.
Use equal weights without the trend filter as a baseline. Keep a final period
untouched while choosing settings, then evaluate it once. The CSV export uses
decimal returns and weights (0.05 means 5%).

Run these PowerShell commands from the directory containing this README.

```powershell
Start-Process .\portfolio_lab.html
# Refresh the default universe
uv run --no-project --no-cache python scripts/refresh_portfolio.py
# Or rebuild with a custom set of USD symbols
uv run --no-project --no-cache python scripts/refresh_portfolio.py GOOGL MU NVDA MSFT
```

Refresh needs internet access to Yahoo Finance. It replaces the local price snapshot
and dashboard. Reload the browser afterwards. The S&P 500 index is always included. Assets enter when enough observations are available. Rate data comes from FRED. The HTML template lives in scripts.
