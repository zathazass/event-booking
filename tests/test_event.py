from datetime import datetime, timedelta

import pytest

from event_booking.domain.errors import (
    DuplicateSeatError,
    SalesClosedError,
    SeatNotFoundError,
    SeatUnavailableError,
)
from event_booking.domain.event import Event
from tests.support.data import (
    ALICE,
    BOB,
    BOOKING_TIME,
    EVENT_SALES_END,
    EVENT_SALES_START,
)
from tests.support.snapshots import snapshot_event
from tests.support.types import EventFactory


def test_t1_1_new_event_has_10_seats(event: Event) -> None:
    assert len(event.seats) == 10


def test_t1_2_all_seats_start_free(event: Event) -> None:
    assert all(seat.is_free for seat in event.seats.values())


def test_t1_3_duplicate_seat_label_rejected(make_event: EventFactory) -> None:
    with pytest.raises(DuplicateSeatError, match="A1"):
        make_event(seat_labels=["A1", "A1"])


def test_t1_4_find_existing_seat(event: Event) -> None:
    assert event.find_seat("A3").label == "A3"


def test_t1_4_find_missing_seat_raises(event: Event) -> None:
    with pytest.raises(SeatNotFoundError, match="Q3"):
        event.find_seat("Q3")


def test_t1_5_empty_name_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="name"):
        make_event(name="")


def test_t1_5_blank_name_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="name"):
        make_event(name="   ")


def test_t1_5_missing_start_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="starts_at"):
        make_event(starts_at=None)


def test_t1_5_naive_start_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        make_event(starts_at=datetime(2026, 12, 1, 10, 0))


def test_event_requires_sales_start(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="sales_start"):
        make_event(sales_start=None)


def test_event_rejects_naive_sales_start(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        make_event(sales_start=datetime(2026, 12, 1, 10, 0))


def test_event_requires_sales_end(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="sales_end"):
        make_event(sales_end=None)


def test_event_rejects_naive_sales_end(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        make_event(sales_end=datetime(2026, 12, 31, 20, 0))


def test_t2_1_book_free_seat(make_event: EventFactory) -> None:
    event = make_event()

    event.book_seat("A1", ALICE, BOOKING_TIME)

    seat = event.find_seat("A1")
    assert not seat.is_free
    assert seat.owner == ALICE


def test_t2_2_book_taken_seat_raises(make_event: EventFactory) -> None:
    event = make_event()

    event.book_seat("A1", ALICE, BOOKING_TIME)

    with pytest.raises(SeatUnavailableError, match="A1"):
        event.book_seat("A1", BOB, BOOKING_TIME)

    assert event.find_seat("A1").owner == ALICE


def test_t2_3_failed_booking_changes_nothing(make_event: EventFactory) -> None:
    event = make_event()
    event.book_seat("A1", ALICE, BOOKING_TIME)
    before = snapshot_event(event)

    with pytest.raises(SeatUnavailableError, match="A1"):
        event.book_seat("A1", BOB, BOOKING_TIME)

    after = snapshot_event(event)

    assert before == after


def test_t2_4_cannot_book_before_sales_start(make_event: EventFactory) -> None:
    event = make_event()
    early = EVENT_SALES_START - timedelta(seconds=1)

    with pytest.raises(SalesClosedError, match="sales open"):
        event.book_seat("A1", ALICE, early)


def test_book_seat_rejects_naive_now(make_event: EventFactory) -> None:
    event = make_event()
    naive_now = datetime(2026, 12, 1, 10, 0)

    with pytest.raises(ValueError, match="timezone-aware"):
        event.book_seat("A1", ALICE, naive_now)


def test_t2_5_can_book_at_exact_sales_start(make_event: EventFactory) -> None:
    event = make_event()
    seat = event.find_seat("A1")

    event.book_seat("A1", ALICE, EVENT_SALES_START)

    assert seat.owner == ALICE


def test_t2_6_cannot_book_at_sales_end(make_event: EventFactory) -> None:
    event = make_event()

    with pytest.raises(SalesClosedError, match="sales closed"):
        event.book_seat("A1", ALICE, EVENT_SALES_END)


def test_event_rejects_sales_end_before_sales_start(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="sales_start must be before sales_end"):
        make_event(sales_start=EVENT_SALES_END, sales_end=EVENT_SALES_START)


def test_event_rejects_zero_length_sales_window(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="sales_start must be before sales_end"):
        make_event(sales_start=EVENT_SALES_START, sales_end=EVENT_SALES_START)


def test_new_event_is_draft(make_event: EventFactory) -> None:
    event = make_event()

    assert event.is_draft is True


def test_publish_makes_event_visible(make_event: EventFactory) -> None:
    event = make_event()
    event.publish()
    assert event.is_draft is False


def test_draft_event_is_not_listed(make_event: EventFactory) -> None:
    event = make_event()

    assert event.is_listed is False


def test_published_event_is_listed(make_event: EventFactory) -> None:
    event = make_event()

    event.publish()

    assert event.is_listed is True
