from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from event_booking.domain.category import Category
from event_booking.domain.clock import Clock
from event_booking.domain.event import Event
from event_booking.domain.money import Money
from event_booking.domain.seat import Seat
from event_booking.service_layer.unit_of_work import UnitOfWork


@dataclass(frozen=True)
class HoldResult:
    seat_labels: tuple[str, ...]
    total: Decimal
    currency: str
    expires_at: datetime


@dataclass(frozen=True)
class SeatResult:
    label: str  # T12.2 adds category, price and status


@dataclass(frozen=True)
class EventResult:
    id: UUID
    name: str
    venue: str
    starts_at: datetime


@dataclass(frozen=True)
class CategoryInput:
    name: str
    price: Decimal
    currency: str
    seat_labels: tuple[str, ...]


@dataclass(frozen=True)
class CreateEvent:
    """Plain data into the service: the mirror of HoldResult coming out."""

    name: str
    venue: str
    starts_at: datetime
    sales_start: datetime
    sales_end: datetime
    seat_labels: tuple[str, ...]
    categories: tuple[CategoryInput, ...]


class EventService:
    def __init__(self, uow: UnitOfWork, clock: Clock) -> None:
        self.uow = uow
        self.clock = clock

    def seat_map(self, event_id: UUID) -> list[SeatResult]:
        with self.uow:  # read only: no commit, so __exit__ rolls back (harmless)
            event = self.uow.events.get(event_id)
        return [SeatResult(label=seat.label) for seat in event.seats.values()]

    def create(self, command: CreateEvent) -> EventResult:
        event = Event(
            id=uuid4(),
            name=command.name,
            starts_at=command.starts_at,
            venue=command.venue,
            seats=[Seat(label) for label in command.seat_labels],
            sales_start=command.sales_start,
            sales_end=command.sales_end,
            clock=self.clock,
            categories=[
                Category(c.name, Money(c.price, c.currency), frozenset(c.seat_labels))
                for c in command.categories
            ],
            discount_codes=[],
        )
        with self.uow:
            self.uow.events.add(event)
            self.uow.commit()
        return EventResult(event.id, event.name, event.venue, event.starts_at)

    def list_published(self) -> list[EventResult]:
        with self.uow:
            events = self.uow.events.list()
        return [
            EventResult(event.id, event.name, event.venue, event.starts_at)
            for event in events
            if event.is_listed
        ]


class BookingService:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    def hold(self, event_id: UUID, labels: list[str], customer: str) -> HoldResult:
        with self.uow:
            event = self.uow.events.get(event_id)
            booking = event.hold_seats(labels, customer)
            self.uow.events.add(event)
            self.uow.commit()
        total = booking.price.total
        return HoldResult(
            seat_labels=booking.seat_labels,
            total=total.value,
            currency=total.currency,
            expires_at=booking.expires_at,
        )
