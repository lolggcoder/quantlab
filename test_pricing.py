import math

import pytest

from bondlab.pricing import bond_price

BASE = dict(face=100, coupon_rate=0.05, years=5, yield_rate=0.05, frequency=1)


@pytest.mark.parametrize("frequency", [1, 2])
@pytest.mark.parametrize("years", [1, 5, 30])
def test_par_when_coupon_equals_yield(years, frequency):
    assert bond_price(100, 0.05, years, 0.05, frequency) == pytest.approx(100)


def test_one_year_annual_at_ten_percent():
    price = bond_price(100, 0.05, 1, 0.10, 1)
    assert price == pytest.approx(105 / 1.10)
    assert round(price, 2) == 95.45


def test_one_year_semiannual():
    # 3 / 1.02 + 103 / 1.02**2
    assert bond_price(100, 0.06, 1, 0.04, 2) == pytest.approx(101.941561)


def test_half_year_maturity_is_valid_when_semiannual():
    assert bond_price(100, 0.05, 2.5, 0.05, 2) == pytest.approx(100)


def test_zero_coupon():
    assert bond_price(100, 0.0, 2, 0.10, 1) == pytest.approx(100 / 1.21)


def test_zero_yield_is_sum_of_cash_flows():
    assert bond_price(100, 0.05, 3, 0.0, 1) == pytest.approx(115)


@pytest.mark.parametrize("frequency", [1, 2])
def test_price_falls_when_yield_rises(frequency):
    yields = [-0.01, 0.0, 0.03, 0.05, 0.10]
    prices = [bond_price(100, 0.05, 10, y, frequency) for y in yields]
    assert all(a > b for a, b in zip(prices, prices[1:]))


@pytest.mark.parametrize("bad", [
    {"face": 0},
    {"face": -100},
    {"face": math.inf},
    {"coupon_rate": -0.01},
    {"years": 0},
    {"years": 2.5},
    {"frequency": 0},
    {"frequency": 4},
    {"yield_rate": -1.0},
    {"yield_rate": math.nan},
])
def test_rejects_invalid_inputs(bad):
    with pytest.raises(ValueError):
        bond_price(**{**BASE, **bad})
