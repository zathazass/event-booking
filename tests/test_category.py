from decimal import Decimal

import pytest

from event_booking.event import Category, Seat
from event_booking.money import Money
from tests.support.data import VIP_CATEGORY_NAME


def test_category_accepts_name_and_price() -> None:
    vip = Category(VIP_CATEGORY_NAME, Money(Decimal("2000.00"), "INR"))

    assert vip.name == VIP_CATEGORY_NAME
    assert vip.price == Money(Decimal("2000.00"), "INR")


def test_seat_accepts_category() -> None:
    vip = Category(VIP_CATEGORY_NAME, Money(Decimal("2000.00"), "INR"))
    vip_seat = Seat("A1", vip)

    assert vip_seat.category.name == VIP_CATEGORY_NAME  # type: ignore


def test_seat_price_returns_category_price() -> None:
    vip = Category(VIP_CATEGORY_NAME, Money(Decimal("2000.00"), "INR"))
    vip_seat = Seat("A1", vip)

    assert vip_seat.price == Money(Decimal("2000.00"), "INR")


def test_seat_price_raises_for_unavailable_category() -> None:
    with pytest.raises(ValueError, match="price is not available"):
        _ = Seat("A1").price
