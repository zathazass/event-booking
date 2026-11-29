from datetime import datetime
from enum import Enum


class SeatStatus(Enum):
    FREE = "free"


class DuplicateSeatError(Exception):
    pass


class SeatNotFoundError(Exception):
    pass


class Seat:
    def __init__(self, label: str) -> None:
        self.label = label
        self._status = SeatStatus.FREE

    @property
    def is_free(self) -> bool:
        return self._status == SeatStatus.FREE

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Seat):
            return NotImplemented
        return self.label == other.label


class Event:
    def __init__(
        self, name: str, starts_at: datetime, venue: str, seats: list[Seat]
    ) -> None:
        self.name = name
        self.starts_at = starts_at
        self.venue = venue
        self.check_duplicate_seats(seats)
        self.seats = seats

    def check_duplicate_seats(self, seats: list[Seat]) -> None:
        seen: set[str] = set()
        for seat in seats:
            if seat.label in seen:
                raise DuplicateSeatError(f"seat {seat.label} is duplicated")
            seen.add(seat.label)

    def find_seat(self, label: str) -> Seat:
        for seat in self.seats:
            if seat.label == label:
                return seat
        raise SeatNotFoundError(f"seat {label} not found")
