import math

import pytest

from calculator import calculate_credit


def _annuity_payment(principal: float, months: int, annual_rate: float) -> float:
    r = (annual_rate / 100) / 12
    if r == 0:
        return principal / months
    factor = (1 + r) ** months
    return principal * (r * factor) / (factor - 1)


def test_annuity_payment_basic():
    amount = 100_000
    months = 12
    rate = 10
    expected = _annuity_payment(amount, months, rate)
    result = calculate_credit(amount, months, rate, "annuity")
    assert result["summary"]["monthly_payment"] == pytest.approx(expected, rel=1e-3)


def test_zero_rate_annuity():
    result = calculate_credit(60_000, 12, 0, "annuity")
    assert result["summary"]["monthly_payment"] == pytest.approx(5000, rel=1e-4)
    assert result["summary"]["overpayment"] == pytest.approx(0, abs=0.01)


def test_prepayment_reduce_payment_lowers_cost():
    base = calculate_credit(200_000, 24, 12, "annuity")
    with_prepay = calculate_credit(
        200_000,
        24,
        12,
        "annuity",
        prepayments=[{"month": 6, "amount": 50_000}],
        strategy="reduce_payment",
    )
    assert with_prepay["summary"]["monthly_payment"] < base["summary"]["monthly_payment"]
    assert with_prepay["summary"]["total_paid"] < base["summary"]["total_paid"]


def test_prepayment_reduce_term_shortens_schedule():
    result = calculate_credit(
        300_000,
        36,
        10,
        "differentiated",
        prepayments=[{"month": 12, "amount": 80_000}],
        strategy="reduce_term",
    )
    assert len(result["schedule"]) < 36

