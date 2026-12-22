"""Pricing for fixed-rate bonds settling on a coupon date."""

import math


def bond_price(face: float, coupon_rate: float, years: float,
               yield_rate: float, frequency: int) -> float:
    """Discount coupons and principal using annual rates expressed as decimals."""
    if not all(map(math.isfinite, (face, coupon_rate, years, yield_rate, frequency))):
        raise ValueError("All inputs must be finite")
    if face <= 0 or years <= 0 or coupon_rate < 0:
        raise ValueError("Face and years must be positive and coupon rate nonnegative")
    if frequency not in (1, 2):
        raise ValueError("Frequency must be 1 or 2")

    count = years * frequency
    if not math.isfinite(count):
        raise ValueError("Period count must be finite")
    periods = round(count)
    if periods < 1 or abs(count - periods) > 1e-9:
        raise ValueError("Maturity must span a positive whole number of periods")
    coupon = face * coupon_rate / frequency
    rate = yield_rate / frequency
    if rate <= -1:
        raise ValueError("Yield per period must exceed -100%")

    price = math.fsum(
        coupon / (1 + rate) ** k
        for k in range(1, periods + 1)
    )
    return price + face / (1 + rate) ** periods
