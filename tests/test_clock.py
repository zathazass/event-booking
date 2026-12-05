from datetime import datetime

import pytest

from event_booking.clock import Clock, SystemClock
from tests.support.clock import FakeClock
from tests.support.data import EVENT_SALES_OPEN, EVENT_STARTS_AT, IST


def test_now_returns_start() -> None:
    start = EVENT_STARTS_AT
    assert FakeClock(start).now() == start


def test_now_twice_returns_same() -> None:
    start = EVENT_STARTS_AT
    clock = FakeClock(start)
    clock.now()
    clock.now()
    assert clock.now() == start


def test_advance_twice_adds_up() -> None:
    start = datetime(2026, 12, 1, 10, 0, tzinfo=IST)
    clock = FakeClock(start)
    clock.advance(minutes=10)
    clock.advance(hours=1)
    assert clock.now() == datetime(2026, 12, 1, 11, 10, tzinfo=IST)


def test_non_tzinfo_raises_error() -> None:
    with pytest.raises(ValueError, match="start must contain tzinfo"):
        FakeClock(datetime(2026, 12, 1, 10, 0))


def test_negative_advance_raises_error() -> None:
    start = datetime(2026, 12, 1, 10, 0, tzinfo=IST)
    clock = FakeClock(start)
    clock.advance(minutes=10)
    with pytest.raises(ValueError, match="must not be negative"):
        clock.advance(minutes=-10)


def test_set_returns_what_is_set() -> None:
    start = datetime(2026, 12, 1, 10, 0, tzinfo=IST)
    clock = FakeClock(start)
    new_start = datetime(2026, 12, 15, 10, 0, tzinfo=IST)
    clock.set(new_start)
    assert clock.now() == new_start


@pytest.fixture(params=["fake", "system"])
def any_clock(request: pytest.FixtureRequest) -> Clock:
    if request.param == "fake":
        return FakeClock(EVENT_SALES_OPEN)
    return SystemClock()


def test_now_is_timezone_aware(any_clock: Clock) -> None:
    assert any_clock.now().tzinfo is not None


def test_now_returns_datetime(any_clock: Clock) -> None:
    assert isinstance(any_clock.now(), datetime)


def test_fake_clock_satisfies_clock_protocol() -> None:
    clock: Clock = FakeClock(EVENT_SALES_OPEN)
    assert clock.now() == EVENT_SALES_OPEN
