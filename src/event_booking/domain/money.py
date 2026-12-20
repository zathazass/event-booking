from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from event_booking.domain.errors import CurrencyMismatchError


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

    def percentage(self, percent: Decimal) -> Money:
        if not isinstance(percent, Decimal):
            raise TypeError("percent must be a Decimal")
        return Money(
            (self.value / Decimal("100") * percent).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            ),
            self.currency,
        )

    def __sub__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise CurrencyMismatchError(
                f"cannot subtract {self.currency} and {other.currency}"
            )
        return Money(self.value - other.value, self.currency)

    def __mul__(self, factor: int) -> Money:
        if not isinstance(factor, int) or isinstance(factor, bool):
            return NotImplemented
        return Money(self.value * factor, self.currency)

    def __gt__(self, other: Money) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise CurrencyMismatchError(
                f"cannot compare {self.currency} and {other.currency}"
            )
        return self.value > other.value
