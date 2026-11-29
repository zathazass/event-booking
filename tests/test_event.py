from typing import Any

import pytest

from event_booking.event import DuplicateSeatError, Event, Seat, SeatNotFoundError


def test_t1_1_new_event_has_10_seats(event: dict[str, Any]) -> None:
    seats = [Seat(label) for label in event["seats"]]
    e = Event(
        event["name"],
        starts_at=event["starts_at"],
        venue=event["venue"],
        seats=seats,
    )
    assert len(e.seats) == 10


def test_t1_2_all_seats_start_free(event: dict[str, Any]) -> None:
    seats = [Seat(label) for label in event["seats"]]
    e = Event(
        event["name"],
        starts_at=event["starts_at"],
        venue=event["venue"],
        seats=seats,
    )
    assert all(seat.is_free for seat in e.seats)


def test_t1_3_duplicate_seat_label_rejected(event: dict[str, Any]) -> None:
    seats = [Seat("A1"), Seat("A1")]
    with pytest.raises(DuplicateSeatError, match="A1"):
        Event(
            event["name"],
            starts_at=event["starts_at"],
            venue=event["venue"],
            seats=seats,
        )


def test_t1_4_find_existing_seat(event: dict[str, Any]) -> None:
    seats = [Seat(label) for label in event["seats"]]
    e = Event(
        event["name"],
        starts_at=event["starts_at"],
        venue=event["venue"],
        seats=seats,
    )
    assert e.find_seat("A3").label == "A3"


def test_t1_4_find_missing_seat_raises(event: dict[str, Any]) -> None:
    seats = [Seat(label) for label in event["seats"]]
    e = Event(
        event["name"],
        starts_at=event["starts_at"],
        venue=event["venue"],
        seats=seats,
    )

    with pytest.raises(SeatNotFoundError, match="Q3"):
        e.find_seat("Q3")
