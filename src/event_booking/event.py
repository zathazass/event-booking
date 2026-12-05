from datetime import datetime, timedelta
from enum import Enum

from event_booking.clock import Clock
from event_booking.errors import (
    AlreadyHeldError,
    DuplicateSeatError,
    SalesClosedError,
    SeatNotFoundError,
    SeatUnavailableError,
)

HOLD_DURATION = timedelta(minutes=10)


class SeatStatus(Enum):
    FREE = "free"
    BOOKED = "booked"
    HELD = "held"


class Seat:
    def __init__(self, label: str) -> None:
        self.label = label
        self._status = SeatStatus.FREE
        self._owner = ""
        self._expires_at: datetime | None = None

    @property
    def is_free(self) -> bool:
        return self._status == SeatStatus.FREE

    def book(self, customer: str) -> None:
        if not self.is_free:
            raise SeatUnavailableError(f"seat {self.label} is not available")
        self._status = SeatStatus.BOOKED
        self._owner = customer

    @property
    def owner(self) -> str | None:
        return self._owner

    def hold(self, customer: str, now: datetime) -> datetime:
        if self._is_already_held(customer, now):
            raise AlreadyHeldError(f"seat {self.label} is already held")
        if self._status == SeatStatus.BOOKED or self._is_hold_active(now):
            raise SeatUnavailableError(f"seat {self.label} is unavailable")
        self._status = SeatStatus.HELD
        self._owner = customer
        self._expires_at = now + HOLD_DURATION
        return self._expires_at

    def _is_hold_active(self, now: datetime) -> bool:
        return (
            self._status == SeatStatus.HELD
            and self._expires_at is not None
            and now < self._expires_at
        )

    def _is_already_held(self, customer: str, now: datetime) -> bool:
        return self._is_hold_active(now) and self.owner == customer

    @property
    def expires_at(self) -> datetime | None:
        return self._expires_at


class Event:
    def __init__(
        self,
        name: str,
        starts_at: datetime,
        venue: str,
        seats: list[Seat],
        sales_open: datetime,
        sales_close: datetime,
        clock: Clock,
    ) -> None:
        self._validate(name, starts_at, sales_open, sales_close)
        self.name = name
        self.starts_at = starts_at
        self.venue = venue
        self.check_duplicate_seats(seats)
        self.seats = seats
        self.sales_open = sales_open
        self.sales_close = sales_close
        self._clock = clock

    @staticmethod
    def _validate(
        name: str,
        starts_at: datetime | None,
        sales_open: datetime | None,
        sales_close: datetime | None,
    ) -> None:
        if not name or not name.strip():
            raise ValueError("name is required")
        if starts_at is None:
            raise ValueError("starts_at is required and should be datetime")
        if starts_at.tzinfo is None:
            raise ValueError("starts_at must be timezone-aware")
        if sales_open is None:
            raise ValueError("sales_open is required and should be datetime")
        if sales_open.tzinfo is None:
            raise ValueError("sales_open must be timezone-aware")
        if sales_close is None:
            raise ValueError("sales_close is required and should be datetime")
        if sales_close.tzinfo is None:
            raise ValueError("sales_close must be timezone-aware")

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

    def book_seat(self, label: str, customer: str, now: datetime) -> None:
        if now.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        if now < self.sales_open:
            raise SalesClosedError(f"sales open at {self.sales_open.isoformat()}")
        if now >= self.sales_close:
            raise SalesClosedError("sales closed")
        self.find_seat(label).book(customer)

    def hold_seat(self, label: str, customer: str) -> datetime:
        return self.find_seat(label).hold(customer, self._clock.now())
