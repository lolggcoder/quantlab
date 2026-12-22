import pytest

from bondlab.pricing import bond_price
from bondlab.ytm import BracketError, yield_to_maturity


@pytest.mark.parametrize("coupon_rate, years, yield_rate, frequency", [
    (0.05, 1, 0.10, 1),
    (0.03, 10, 0.045, 2),
    (0.00, 5, 0.04, 1),
    (0.08, 30, 0.02, 2),
    (0.01, 3, -0.005, 1),
])
def test_price_then_solve_recovers_yield(coupon_rate, years, yield_rate,
                                         frequency):
    price = bond_price(100, coupon_rate, years, yield_rate, frequency)
    solved = yield_to_maturity(price, 100, coupon_rate, years, frequency)
    assert solved == pytest.approx(yield_rate, abs=1e-8)


@pytest.mark.parametrize("price", [500.0, 10.0])
def test_unbracketed_root_raises(price):
    # From y = -50% to 100%, this bond's price runs from 210 down to 52.50.
    with pytest.raises(BracketError):
        yield_to_maturity(price, 100, 0.05, 1, 1)


@pytest.mark.parametrize("price", [0.0, -5.0, float("nan")])
def test_invalid_price_raises(price):
    with pytest.raises(ValueError):
        yield_to_maturity(price, 100, 0.05, 1, 1)
