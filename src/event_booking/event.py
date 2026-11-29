from datetime import datetime
from enum import Enum


class SeatStatus(Enum):
    FREE = "free"


class Seat:
    def __init__(self, label: str) -> None:
        self.label = label
        self._status = SeatStatus.FREE

    @property
    def is_free(self) -> bool:
        return self._status == SeatStatus.FREE


class Event:
    def __init__(
        self, name: str, starts_at: datetime, venue: str, seats: list[Seat]
    ) -> None:
        self.name = name
        self.starts_at = starts_at
        self.venue = venue
        self.seats = seats
