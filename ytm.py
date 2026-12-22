"""Yield to maturity by bisection."""

import math

from bondlab.pricing import bond_price


class BracketError(ValueError):
    """The target price is not between the prices at `low` and `high`."""


def yield_to_maturity(price: float, face: float, coupon_rate: float,
                      years: float, frequency: int, low: float = -0.5,
                      high: float = 1.0, tol: float = 1e-10,
                      max_iter: int = 100) -> float:
    """Return the yield at which bond_price(...) equals `price`.

    Bisect f(y) = bond_price(..., y, ...) - price. f is strictly decreasing,
    so the root is bracketed when f(low) >= 0 >= f(high).

    Stop when the bracket is narrower than `tol`.

    Raise:
      ValueError    if price is not a positive finite number
      BracketError  if the root is not bracketed (say the price and bracket)
      RuntimeError  if max_iter is reached without converging
    """
    if not math.isfinite(price) or price <= 0:
        raise ValueError("Price must be positive and finite")
    if not math.isfinite(tol) or tol <= 0:
        raise ValueError("Tolerance must be positive and finite")

    def residual(yield_rate):
        return bond_price(face, coupon_rate, years, yield_rate, frequency) - price

    left, right = residual(low), residual(high)
    if low > high or left < 0 or right > 0:
        raise BracketError(f"Price {price} is not bracketed by yields [{low}, {high}]")
    if left == 0:
        return low
    if right == 0:
        return high

    for _ in range(max_iter):
        mid = (low + high) / 2
        if high - low < tol:
            return mid
        difference = residual(mid)
        if difference == 0:
            return mid
        if difference > 0:
            low = mid
        else:
            high = mid
    if high - low < tol:
        return (low + high) / 2
    raise RuntimeError(f"Yield did not converge after {max_iter} iterations")
