from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum

from event_booking.clock import Clock
from event_booking.errors import (
    AlreadyHeldError,
    DuplicateCategoryError,
    DuplicateSeatCategoryError,
    DuplicateSeatError,
    SalesClosedError,
    SeatNotFoundError,
    SeatUnavailableError,
    UncategorisedSeatError,
)
from event_booking.money import Money

# from event_booking.money import Money

HOLD_DURATION = timedelta(minutes=10)
BOOKING_FEE = Decimal("50.00")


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

    def hold(self, customer: str, now: datetime) -> Hold:
        if self._is_already_held(customer, now):
            raise AlreadyHeldError(f"seat {self.label} is already held")
        if self._status == SeatStatus.BOOKED or self._is_hold_active(now):
            raise SeatUnavailableError(f"seat {self.label} is unavailable")
        self._status = SeatStatus.HELD
        self._owner = customer
        self._expires_at = now + HOLD_DURATION
        return Hold(self.label, self.owner, self.price, self.expires_at)  # type: ignore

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


@dataclass
class Category:
    name: str
    price: Money
    seat_labels: frozenset[str] = frozenset()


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
        categories: list[Category],
    ) -> None:
        self._validate(name, starts_at, sales_open, sales_close)
        self.name = name
        self.starts_at = starts_at
        self.venue = venue
        self._check_duplicate_seats(seats)
        self.seats = self._index_seats(seats)
        self.sales_open = sales_open
        self.sales_close = sales_close
        self._clock = clock
        self._check_duplicate_categories(categories)
        self._categories = categories
        self._assign_categories()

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
        if sales_open > sales_close:
            raise ValueError("sales_close not before sales_open")

    @staticmethod
    def _check_duplicate_seats(seats: list[Seat]) -> None:
        seen: set[str] = set()
        for seat in seats:
            if seat.label in seen:
                raise DuplicateSeatError(f"seat {seat.label} is duplicated")
            seen.add(seat.label)

    @staticmethod
    def _index_seats(seats: list[Seat]) -> dict[str, Seat]:
        return {seat.label: seat for seat in seats}

    def find_seat(self, label: str) -> Seat:
        seat = self.seats.get(label)
        if seat is None:
            raise SeatNotFoundError(f"seat {label} not found")
        return seat

    def book_seat(self, label: str, customer: str, now: datetime) -> None:
        if now.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        if now < self.sales_open:
            raise SalesClosedError(f"sales open at {self.sales_open.isoformat()}")
        if now >= self.sales_close:
            raise SalesClosedError("sales closed")
        self.find_seat(label).book(customer)

    def hold_seat(self, label: str, customer: str) -> Hold:
        return self.find_seat(label).hold(customer, self._clock.now())

    @staticmethod
    def _check_duplicate_categories(categories: list[Category]) -> None:
        by_name: set[str] = set()
        for category in categories:
            if category.name in by_name:
                raise DuplicateCategoryError(f"category {category.name} is duplicated")
            by_name.add(category.name)

    def _assign_categories(self) -> None:
        covered: set[str] = set()
        for category in self._categories:
            for label in sorted(category.seat_labels):
                if label not in self.seats:
                    raise SeatNotFoundError(
                        f"category {category.name} names unknown seat {label}"
                    )
                if label in covered:
                    raise DuplicateSeatCategoryError(
                        f"seat {label} is in more than one category"
                    )
                covered.add(label)
                self.seats[label]._assign_category(category)
        missing = sorted(set(self.seats) - covered)
        if missing:
            raise UncategorisedSeatError(f"seats without a category: {missing}")

    def price_for(self, label: str) -> Money:
        return self.find_seat(label).price

    def _find_category(self, name: str) -> Category:
        for category in self._categories:
            if category.name == name:
                return category
        raise ValueError(f"category {name} is invalid")

    def get_category_price(self, name: str) -> Money:
        return self._find_category(name).price

    def set_category_price(self, name: str, price: Money) -> None:
        if not isinstance(price, Money):
            raise TypeError(f"price {price} must be a Money")
        self._find_category(name).price = price


class DiscountType(Enum):
    percent = "percent"
    money = "money"


@dataclass(frozen=True)
class DiscountCode:
    label: str
    discount: Decimal
    type: DiscountType


@dataclass(frozen=True)
class PriceBreakdown:
    tickets: Money
    discount: Money
    fees: Money
    total: Money


def price_order(
    ticket_prices: list[Money], code: DiscountCode | None
) -> PriceBreakdown:
    if not ticket_prices:
        raise ValueError("ticket_prices are empty")
    zero = Money(Decimal("0"), ticket_prices[0].currency)
    fees = Money(BOOKING_FEE, "INR") * len(ticket_prices)
    tickets_sum = sum(ticket_prices, start=zero)
    discounts = zero
    if code and code.type == DiscountType.percent:
        discounts = sum(
            [ticket.percentage(code.discount) for ticket in ticket_prices], start=zero
        )
    elif code and code.type == DiscountType.money:
        discounts = Money(code.discount, "INR")

    total = tickets_sum - discounts + fees

    if discounts > tickets_sum:
        discounts = tickets_sum
        total = fees
    return PriceBreakdown(tickets_sum, discounts, fees, total)
