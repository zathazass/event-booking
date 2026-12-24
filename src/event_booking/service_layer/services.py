from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from event_booking.service_layer.unit_of_work import UnitOfWork


@dataclass(frozen=True)
class HoldResult:
    seat_labels: tuple[str, ...]
    total: Decimal
    currency: str
    expires_at: datetime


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
