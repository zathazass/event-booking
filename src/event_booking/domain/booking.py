from dataclasses import dataclass
from datetime import datetime

from event_booking.domain.pricing import PriceBreakdown
from event_booking.domain.seat import Hold


@dataclass(frozen=True)
class Booking:
    # One customer's seats for one event, all held together (BR-3).
    # The price is computed once at hold time, so it is locked (BR-5).
    customer: str
    holds: tuple[Hold, ...]
    expires_at: datetime
    price: PriceBreakdown

    @property
    def seat_labels(self) -> tuple[str, ...]:
        return tuple(hold.seat_label for hold in self.holds)
