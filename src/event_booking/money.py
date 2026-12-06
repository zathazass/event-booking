from dataclasses import dataclass
from decimal import Decimal

from event_booking.errors import CurrencyMismatchError


@dataclass(frozen=True)
class Money:
    value: Decimal
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, Decimal):
            raise TypeError("value must be a Decimal")

    def __add__(self, other: Money) -> Money:
        # floats: 0.1 + 0.2 == 0.30000000000000004, which is why Money uses Decimal
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise CurrencyMismatchError(
                f"cannot add {self.currency} and {other.currency}"
            )
        return Money(self.value + other.value, self.currency)
