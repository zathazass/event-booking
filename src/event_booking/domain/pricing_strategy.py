from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from event_booking.domain.money import Money


class PricingStrategy(Protocol):
    def discount(self, ticket_prices: list[Money], now: datetime) -> Money: ...


@dataclass(frozen=True)
class PercentStrategy:
    percent: Decimal

    def discount(self, ticket_prices: list[Money], now: datetime) -> Money:
        zero = Money(Decimal("0"), ticket_prices[0].currency)
        total = sum(ticket_prices, start=zero)
        return total.percentage(self.percent)


@dataclass(frozen=True)
class FlatStrategy:
    amount: Decimal

    def discount(self, ticket_prices: list[Money], now: datetime) -> Money:
        return Money(self.amount, ticket_prices[0].currency)


@dataclass(frozen=True)
class EarlyBirdStrategy:
    percent: Decimal
    cutoff: datetime

    def discount(self, ticket_prices: list[Money], now: datetime) -> Money:
        zero = Money(Decimal("0"), ticket_prices[0].currency)
        if now >= self.cutoff:
            return zero
        total = sum(ticket_prices, start=zero)
        return total.percentage(self.percent)


@dataclass(frozen=True)
class FirstFreeStrategy:
    def discount(self, ticket_prices: list[Money], now: datetime) -> Money:
        return ticket_prices[0]
