from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from event_booking.domain.category import Category
from event_booking.domain.errors import AlreadyHeldError, SeatUnavailableError
from event_booking.domain.money import Money

HOLD_DURATION = timedelta(minutes=10)


@dataclass(frozen=True)
class Hold:
    seat_label: str
    customer: str
    price: Money
    expires_at: datetime


class SeatStatus(Enum):
    FREE = "free"
    BOOKED = "booked"
    HELD = "held"


class Seat:
    def __init__(self, label: str, category: Category | None = None) -> None:
        self.label = label
        self._status = SeatStatus.FREE
        self._owner: str | None = None
        self._expires_at: datetime | None = None

        if category is not None and not isinstance(category, Category):
            raise TypeError("category must be a Category")

        self._category = category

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

    @property
    def status(self) -> SeatStatus:
        return self._status

    def ensure_holdable(self, customer: str, now: datetime) -> None:
        # Raises if hold() would fail; never changes the seat.
        if self._is_already_held(customer, now):
            raise AlreadyHeldError(f"seat {self.label} is already held")
        if self._status == SeatStatus.BOOKED or self._is_hold_active(now):
            raise SeatUnavailableError(f"seat {self.label} is unavailable")

    def hold(self, customer: str, now: datetime) -> Hold:
        self.ensure_holdable(customer, now)
        price = self.price
        self._status = SeatStatus.HELD
        self._owner = customer
        expires_at = now + HOLD_DURATION
        self._expires_at = expires_at
        return Hold(self.label, customer, price, expires_at)

    def _is_hold_active(self, now: datetime) -> bool:
        return (
            self._status == SeatStatus.HELD
            and self._expires_at is not None
            and now < self._expires_at
        )

    def _is_already_held(self, customer: str, now: datetime) -> bool:
        return self._is_hold_active(now) and self.owner == customer

    def is_held_by(self, customer: str, now: datetime) -> bool:
        return self._is_already_held(customer, now)

    @property
    def expires_at(self) -> datetime | None:
        return self._expires_at

    @property
    def category(self) -> Category | None:
        return self._category

    @property
    def price(self) -> Money:
        if not isinstance(self.category, Category):
            raise ValueError("seat price is not available")
        return self.category.price

    def _assign_category(self, category: Category) -> None:
        # Called only by Event.__init__
        if not isinstance(category, Category):
            raise TypeError("category must be a Category")
        self._category = category

    @classmethod
    def restore(
        cls,
        label: str,
        status: SeatStatus,
        owner: str | None,
        expires_at: datetime | None,
    ) -> Seat:
        if status == SeatStatus.FREE and (owner is not None or expires_at is not None):
            raise ValueError("invalid seat state")
        if status == SeatStatus.HELD and (owner is None or expires_at is None):
            raise ValueError("invalid seat state")
        if status == SeatStatus.BOOKED and (owner is None or expires_at is not None):
            raise ValueError("invalid seat state")
        seat = cls(label)
        seat._status = status
        seat._owner = owner
        seat._expires_at = expires_at
        return seat
