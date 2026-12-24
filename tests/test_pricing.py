from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from event_booking.domain.errors import (
    CurrencyMismatchError,
)
from event_booking.domain.event import Event
from event_booking.domain.money import Money
from event_booking.domain.pricing import DiscountCode, price_order
from event_booking.domain.pricing_strategy import (
    FlatStrategy,
)
from tests.support.clock import FakeClock
from tests.support.data import (
    BIG5000,
    EARLY_BIRD,
    EARLY_BIRD_CUTOFF,
    FIRST_FREE,
    FREE,
    SAVE10,
)


def test_t4_6_save10_discount(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")] * 2
    result = price_order(prices, SAVE10, now)

    assert result.tickets == Money(Decimal("2000.00"), "INR")
    assert result.discount == Money(Decimal("200.00"), "INR")
    assert result.fees == Money(Decimal("100.00"), "INR")
    assert result.total == Money(Decimal("1900.00"), "INR")


def test_t4_7_discount_never_negative(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")] * 3
    result = price_order(prices, BIG5000, now)

    assert result.tickets == Money(Decimal("3000.00"), "INR")
    assert result.discount == Money(Decimal("3000.00"), "INR")
    assert result.fees == Money(Decimal("150.00"), "INR")
    assert result.total == Money(Decimal("150.00"), "INR")


def test_t4_7_flat_discount_below_total_is_applied_fully(now: datetime) -> None:
    prices = [Money(Decimal("5001.00"), "INR")]
    result = price_order(prices, BIG5000, now)

    assert result.tickets == Money(Decimal("5001.00"), "INR")
    assert result.discount == Money(Decimal("5000.00"), "INR")
    assert result.fees == Money(Decimal("50.00"), "INR")
    assert result.total == Money(Decimal("51.00"), "INR")


def test_t4_7_full_percent_discount_still_charges_fee(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")]
    result = price_order(prices, FREE, now)

    assert result.tickets == Money(Decimal("1000.00"), "INR")
    assert result.discount == Money(Decimal("1000.00"), "INR")
    assert result.fees == Money(Decimal("50.00"), "INR")
    assert result.total == Money(Decimal("50.00"), "INR")


def test_price_order_without_code_has_zero_discount(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")] * 2

    result = price_order(prices, None, now)

    assert result.discount == Money(Decimal("0.00"), "INR")
    assert result.fees == Money(Decimal("100.00"), "INR")
    assert result.total == Money(Decimal("2100.00"), "INR")


def test_price_order_rejects_empty_ticket_list(now: datetime) -> None:
    with pytest.raises(ValueError, match="empty"):
        price_order([], None, now)


def test_price_order_rejects_mixed_currencies(now: datetime) -> None:
    prices = [Money(Decimal("1000"), "INR"), Money(Decimal("10"), "USD")]

    with pytest.raises(CurrencyMismatchError):
        price_order(prices, None, now)


def test_flat_discount_equal_to_tickets_leaves_fee_only(
    now: datetime,
) -> None:
    prices = [Money(Decimal("5000.00"), "INR")]

    result = price_order(prices, BIG5000, now)

    assert result.discount == Money(Decimal("5000.00"), "INR")
    assert result.total == Money(Decimal("50.00"), "INR")  # fee only


def test_percent_code_discounts_tickets_but_not_fee(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")]

    result = price_order(prices, SAVE10, now)

    assert result.discount == Money(Decimal("100.00"), "INR")
    assert result.total == Money(Decimal("950.00"), "INR")


def test_t5_1_flat_strategy_takes_200_off(event: Event, now: datetime) -> None:
    ticket_prices = [event.price_for("A3"), event.price_for("A4")]
    flat200 = DiscountCode("FLAT200", FlatStrategy(Decimal("200")))
    price = price_order(ticket_prices, flat200, now)

    assert price.tickets == Money(Decimal("2000"), "INR")
    assert price.discount == Money(Decimal("200"), "INR")
    assert price.total - price.fees == Money(Decimal("1800"), "INR")


def test_t5_2_percentage_strategy_takes_10_percent_off(
    event: Event, now: datetime
) -> None:
    ticket_prices = [event.price_for("A3"), event.price_for("A4")]
    price = price_order(ticket_prices, SAVE10, now)

    assert price.discount == Money(Decimal("200"), "INR")


def test_t5_3_early_bird_applies_before_cutoff(event: Event, clock: FakeClock) -> None:
    clock.set(EARLY_BIRD_CUTOFF - timedelta(minutes=1))
    ticket_prices = [event.price_for("A3")]
    price = price_order(ticket_prices, EARLY_BIRD, clock.now())

    assert price.discount == Money(Decimal("200"), "INR")
    assert price.tickets - price.discount == Money(Decimal("800"), "INR")


def test_t5_4_early_bird_gives_nothing_at_cutoff(
    event: Event, clock: FakeClock
) -> None:
    clock.set(EARLY_BIRD_CUTOFF)
    ticket_prices = [event.price_for("A3")]
    price = price_order(ticket_prices, EARLY_BIRD, clock.now())

    assert price.discount == Money(Decimal("0"), "INR")
    assert price.tickets - price.discount == Money(Decimal("1000"), "INR")


def test_t5_5_new_strategy_works_without_editing_pricing(
    event: Event, clock: FakeClock
) -> None:
    ticket_prices = [event.price_for("A3")]
    price = price_order(ticket_prices, FIRST_FREE, clock.now())

    assert price.discount == Money(Decimal("1000"), "INR")
