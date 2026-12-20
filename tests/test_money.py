from decimal import Decimal

import pytest

from event_booking.domain.errors import (
    CurrencyMismatchError,
)
from event_booking.domain.money import Money


def test_t4_2_money_rejects_float() -> None:
    with pytest.raises(TypeError, match="Decimal"):
        Money(0.1, "INR")  # type: ignore[arg-type]


def test_money_accepts_decimal() -> None:
    money = Money(Decimal("0.1"), "INR")

    assert money.value == Decimal("0.1")
    assert money.currency == "INR"


def test_t4_3_money_addition_is_exact() -> None:
    paise_10 = Money(Decimal("0.10"), "INR")
    paise_20 = Money(Decimal("0.20"), "INR")
    paise_30 = Money(Decimal("0.30"), "INR")

    assert paise_10 + paise_20 == paise_30


def test_money_add_rejects_non_money() -> None:
    with pytest.raises(TypeError, match="unsupported operand"):
        Money(Decimal("2"), "INR") + 5  # type: ignore[operator]


def test_t4_4_cannot_add_different_currencies() -> None:
    inr = Money(Decimal("100"), "INR")
    usd = Money(Decimal("100"), "USD")

    with pytest.raises(CurrencyMismatchError, match="INR"):
        _ = inr + usd


def test_t4_8_discount_rounds_half_up() -> None:
    amount = Money(Decimal("999"), "INR")

    assert amount.percentage(Decimal("12.5")) == Money(Decimal("124.88"), "INR")


def test_money_percentage_rejects_non_decimal() -> None:
    amount = Money(Decimal("999"), "INR")

    with pytest.raises(TypeError, match="Decimal"):
        amount.percentage(4.5)  # type: ignore[arg-type]


def test_money_subtract_returns_difference() -> None:
    hundred = Money(Decimal("100"), "INR")
    fifty = Money(Decimal("50"), "INR")
    assert hundred - fifty == fifty


def test_money_subtract_rejects_different_currencies() -> None:
    hundred = Money(Decimal("100"), "INR")
    fifty = Money(Decimal("50"), "USD")
    with pytest.raises(CurrencyMismatchError, match="subtract"):
        _ = hundred - fifty


def test_money_subtract_rejects_non_money() -> None:
    hundred = Money(Decimal("100"), "INR")
    fifty = 50
    with pytest.raises(TypeError, match="unsupported operand"):
        _ = hundred - fifty  # type: ignore[operator]


def test_money_multiply_by_int_returns_money() -> None:
    fifty = Money(Decimal("50"), "INR")
    assert fifty * 2 == Money(Decimal("100"), "INR")


@pytest.mark.parametrize(
    "bad_factor",
    [
        pytest.param(Money(Decimal("50"), "INR"), id="money"),
        pytest.param(2.5, id="float"),
        pytest.param(True, id="bool"),
        pytest.param(Decimal("2"), id="decimal"),
    ],
)
def test_money_multiply_rejects_non_int(bad_factor: object) -> None:
    fifty = Money(Decimal("50"), "INR")

    with pytest.raises(TypeError, match="unsupported operand"):
        _ = fifty * bad_factor  # type: ignore[operator]


def test_money_greater_than_when_amount_is_larger() -> None:
    assert Money(Decimal("100"), "INR") > Money(Decimal("50"), "INR")


def test_money_not_greater_than_when_amount_is_smaller() -> None:
    assert not Money(Decimal("50"), "INR") > Money(Decimal("100"), "INR")


def test_money_not_greater_than_when_equal() -> None:
    assert not Money(Decimal("100"), "INR") > Money(Decimal("100"), "INR")


def test_money_greater_than_ignores_trailing_zeros() -> None:
    assert not Money(Decimal("100.00"), "INR") > Money(Decimal("100"), "INR")


def test_money_greater_than_rejects_different_currencies() -> None:
    with pytest.raises(CurrencyMismatchError, match="compare"):
        _ = Money(Decimal("100"), "INR") > Money(Decimal("1"), "USD")


def test_money_greater_than_rejects_non_money() -> None:
    with pytest.raises(TypeError, match="not supported"):
        _ = Money(Decimal("100"), "INR") > 50  # type: ignore[operator]
