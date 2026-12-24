from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from event_booking.domain.money import Money
from event_booking.domain.pricing_strategy import PricingStrategy

BOOKING_FEE = Decimal("50.00")


@dataclass(frozen=True)
class DiscountCode:
    label: str
    strategy: PricingStrategy
    expires_at: datetime | None = None
    max_uses: int | None = None

    def is_exhausted(self, used: int) -> bool:
        if self.max_uses is None or self.max_uses == 0:
            return False
        return used >= self.max_uses


@dataclass(frozen=True)
class PriceBreakdown:
    tickets: Money
    discount: Money
    fees: Money
    total: Money


def price_order(
    ticket_prices: list[Money], code: DiscountCode | None, now: datetime
) -> PriceBreakdown:
    if not ticket_prices:
        raise ValueError("ticket_prices are empty")
    currency = ticket_prices[0].currency
    zero = Money(Decimal("0"), currency)
    fees = Money(BOOKING_FEE, currency) * len(ticket_prices)
    tickets_sum = sum(ticket_prices, start=zero)
    discounts = zero
    if code:
        discounts = code.strategy.discount(ticket_prices, now)

    if discounts > tickets_sum:
        discounts = tickets_sum
    total = tickets_sum - discounts + fees
    return PriceBreakdown(tickets_sum, discounts, fees, total)
