from collections.abc import Callable, Iterable
from datetime import datetime

import pytest

from event_booking.event import Event, Seat
from tests.support.clock import FakeClock
from tests.support.data import (
    EVENT_NAME,
    EVENT_SALES_CLOSE,
    EVENT_SALES_OPEN,
    EVENT_STARTS_AT,
    EVENT_VENUE,
    SEAT_LABELS,
)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(EVENT_SALES_OPEN)


EventFactory = Callable[..., Event]


@pytest.fixture
def make_event(clock: FakeClock) -> EventFactory:
    def _make_event(
        name: str = EVENT_NAME,
        venue: str = EVENT_VENUE,
        starts_at: datetime = EVENT_STARTS_AT,
        seat_labels: Iterable[str] = SEAT_LABELS,
        sales_open: datetime = EVENT_SALES_OPEN,
        sales_close: datetime = EVENT_SALES_CLOSE,
    ) -> Event:
        return Event(
            name,
            starts_at=starts_at,
            venue=venue,
            seats=[Seat(label) for label in seat_labels],
            sales_open=sales_open,
            sales_close=sales_close,
            clock=clock,
        )

    return _make_event


@pytest.fixture
def event(make_event: EventFactory) -> Event:
    return make_event()
