from collections.abc import Callable, Iterable
from datetime import datetime

import pytest

from event_booking.event import Category, DiscountCode, Event, Seat
from event_booking.money import Money
from tests.support.clock import FakeClock
from tests.support.data import (
    EVENT_NAME,
    EVENT_SALES_CLOSE,
    EVENT_SALES_OPEN,
    EVENT_STARTS_AT,
    EVENT_VENUE,
    EXPIRED5,
    ONEUSE,
    REGULAR_CATEGORY_NAME,
    REGULAR_PRICE,
    REGULAR_SEAT_LABELS,
    SAVE10,
    SEAT_LABELS,
    VIP_CATEGORY_NAME,
    VIP_PRICE,
    VIP_SEAT_LABELS,
)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(EVENT_SALES_OPEN)


@pytest.fixture
def now() -> datetime:
    return EVENT_SALES_OPEN


@pytest.fixture
def discount_codes() -> list[DiscountCode]:
    return [EXPIRED5, ONEUSE, SAVE10]


EventFactory = Callable[..., Event]


@pytest.fixture
def vip_category() -> Category:
    return Category(
        VIP_CATEGORY_NAME, Money(VIP_PRICE, "INR"), frozenset(VIP_SEAT_LABELS)
    )


@pytest.fixture
def regular_category() -> Category:
    return Category(
        REGULAR_CATEGORY_NAME,
        Money(REGULAR_PRICE, "INR"),
        frozenset(REGULAR_SEAT_LABELS),
    )


@pytest.fixture
def standard_categories(
    vip_category: Category, regular_category: Category
) -> list[Category]:
    return [vip_category, regular_category]


@pytest.fixture
def make_event(
    clock: FakeClock,
    standard_categories: list[Category],
    discount_codes: list[DiscountCode],
) -> EventFactory:
    def _make_event(
        name: str = EVENT_NAME,
        venue: str = EVENT_VENUE,
        starts_at: datetime = EVENT_STARTS_AT,
        seat_labels: Iterable[str] = SEAT_LABELS,
        sales_open: datetime = EVENT_SALES_OPEN,
        sales_close: datetime = EVENT_SALES_CLOSE,
        categories: list[Category] | None = None,
        discount_codes: list[DiscountCode] = discount_codes,
    ) -> Event:
        return Event(
            name,
            starts_at=starts_at,
            venue=venue,
            seats=[Seat(label) for label in seat_labels],
            sales_open=sales_open,
            sales_close=sales_close,
            clock=clock,
            categories=(standard_categories if categories is None else categories),
            discount_codes=discount_codes,
        )

    return _make_event


@pytest.fixture
def event(make_event: EventFactory) -> Event:
    return make_event()
