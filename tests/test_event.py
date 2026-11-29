from typing import Any

from event_booking.event import Event, Seat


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
