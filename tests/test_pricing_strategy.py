from datetime import datetime, timedelta
from decimal import Decimal

from event_booking.money import Money
from event_booking.pricing_strategy import (
    EarlyBirdStrategy,
    FlatStrategy,
    PercentStrategy,
)
from tests.support.data import EARLY_BIRD_CUTOFF


def test_percent_strategy_10_returns_200_for_2000(now: datetime) -> None:
    percent_strategy = PercentStrategy(Decimal("10"))
    ticket_prices = [Money(Decimal("1000"), "INR"), Money(Decimal("1000"), "INR")]
    discount = percent_strategy.discount(ticket_prices, now)

    assert discount == Money(Decimal("200"), "INR")


def test_flat_strategy_200_returns_200_for_2000(now: datetime) -> None:
    percent_strategy = FlatStrategy(Decimal("200"))
    ticket_prices = [Money(Decimal("1000"), "INR"), Money(Decimal("1000"), "INR")]
    discount = percent_strategy.discount(ticket_prices, now)

    assert discount == Money(Decimal("200"), "INR")


def test_percent_strategy_discounts_total(now: datetime) -> None:
    prices = [Money(Decimal("1000"), "INR")] * 2
    assert PercentStrategy(Decimal("10")).discount(prices, now) == Money(
        Decimal("200"), "INR"
    )


def test_percent_strategy_rounds_once_on_total(now: datetime) -> None:
    prices = [Money(Decimal("999"), "INR")] * 3
    assert PercentStrategy(Decimal("12.5")).discount(prices, now) == Money(
        Decimal("374.63"), "INR"
    )


def test_flat_strategy_returns_amount(now: datetime) -> None:
    prices = [Money(Decimal("1000"), "INR")] * 2
    assert FlatStrategy(Decimal("200")).discount(prices, now) == Money(
        Decimal("200"), "INR"
    )


def test_early_bird_applies_before_cutoff() -> None:
    strategy = EarlyBirdStrategy(Decimal("20"), EARLY_BIRD_CUTOFF)
    prices = [Money(Decimal("1000"), "INR")]
    now = EARLY_BIRD_CUTOFF - timedelta(minutes=1)

    assert strategy.discount(prices, now) == Money(Decimal("200.00"), "INR")
