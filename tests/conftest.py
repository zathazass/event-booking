from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

import pytest

from event_booking.adapters.repository import (
    DjangoEventRepository,
    InMemoryEventRepository,
)
from event_booking.domain.category import Category
from event_booking.domain.event import Event
from event_booking.domain.money import Money
from event_booking.domain.pricing import DiscountCode
from event_booking.domain.repository import EventRepository
from event_booking.domain.seat import Seat
from tests.support.clock import FakeClock
from tests.support.data import (
    EVENT_ID,
    EVENT_NAME,
    EVENT_SALES_END,
    EVENT_SALES_START,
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
from tests.support.fakes import FakeUnitOfWork
from tests.support.types import EventFactory


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(EVENT_SALES_START)


@pytest.fixture
def now() -> datetime:
    return EVENT_SALES_START


@pytest.fixture
def discount_codes() -> list[DiscountCode]:
    return [EXPIRED5, ONEUSE, SAVE10]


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
        id: UUID = EVENT_ID,
        name: str = EVENT_NAME,
        venue: str = EVENT_VENUE,
        starts_at: datetime = EVENT_STARTS_AT,
        seat_labels: Iterable[str] = SEAT_LABELS,
        sales_start: datetime = EVENT_SALES_START,
        sales_end: datetime = EVENT_SALES_END,
        categories: list[Category] | None = None,
        discount_codes: list[DiscountCode] = discount_codes,
    ) -> Event:
        return Event(
            id,
            name,
            starts_at=starts_at,
            venue=venue,
            seats=[Seat(label) for label in seat_labels],
            sales_start=sales_start,
            sales_end=sales_end,
            clock=clock,
            categories=(standard_categories if categories is None else categories),
            discount_codes=discount_codes,
        )

    return _make_event


@pytest.fixture
def event(make_event: EventFactory) -> Event:
    return make_event()


# The postgres case carries the django_db mark so pytest-django knows at collection
# time that it needs the test database. Asking for "db" only at runtime
# (request.getfixturevalue) let these tests run first, against the dev database.
@pytest.fixture(
    params=["memory", pytest.param("postgres", marks=pytest.mark.django_db)]
)
def repo(request: pytest.FixtureRequest, clock: FakeClock) -> EventRepository:
    if request.param == "memory":
        return InMemoryEventRepository()
    return DjangoEventRepository(clock)


@pytest.fixture
def uow(event: Event) -> FakeUnitOfWork:
    fake = FakeUnitOfWork()
    fake.events.add(event)
    return fake
