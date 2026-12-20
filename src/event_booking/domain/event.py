from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from uuid import UUID

from event_booking.domain.clock import Clock
from event_booking.domain.errors import (
    AlreadyHeldError,
    CategoryNotFoundError,
    DiscountRejectedError,
    DuplicateCategoryError,
    DuplicateSeatCategoryError,
    DuplicateSeatError,
    RejectionReason,
    SalesClosedError,
    SeatNotFoundError,
    SeatUnavailableError,
    TicketLimitExceededError,
    UncategorisedSeatError,
)
from event_booking.domain.money import Money
from event_booking.domain.pricing_strategy import (
    PricingStrategy,
)

# from event_booking.domain.money import Money

HOLD_DURATION = timedelta(minutes=10)
BOOKING_FEE = Decimal("50.00")
MAX_TICKET_LIMIT = 6


@dataclass(frozen=True)
class Hold:
    seat_label: str
    customer: str
    price: Money
    expires_at: datetime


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
        if status == SeatStatus.FREE and (owner is not None and expires_at is not None):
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


class Category:
    def __init__(
        self, name: str, price: Money, seat_labels: frozenset[str] = frozenset()
    ) -> None:
        self.name = name
        self._price = price
        self.seat_labels = seat_labels

    @property
    def price(self) -> Money:
        return self._price

    def _change_price(self, price: Money) -> None:
        # Called only by Event.set_category_price
        self._price = price


class Event:
    def __init__(
        self,
        id: UUID,
        name: str,
        starts_at: datetime,
        venue: str,
        seats: list[Seat],
        sales_start: datetime,
        sales_end: datetime,
        clock: Clock,
        categories: list[Category],
        discount_codes: list[DiscountCode],
    ) -> None:
        self._validate(name, starts_at, sales_start, sales_end)
        self.id = id
        self.name = name
        self.starts_at = starts_at
        self.venue = venue
        self._check_duplicate_seats(seats)
        self._seats = self._index_seats(seats)
        self.sales_start = sales_start
        self.sales_end = sales_end
        self._clock = clock
        self._check_duplicate_categories(categories)
        self._categories = categories
        self._assign_categories()
        self._discount_codes = {c.label: c for c in discount_codes}
        self._redeemed: dict[str, list[str]] = {}

    @staticmethod
    def _validate(
        name: str,
        starts_at: datetime | None,
        sales_start: datetime | None,
        sales_end: datetime | None,
    ) -> None:
        if not name or not name.strip():
            raise ValueError("name is required")
        Event._require_aware("starts_at", starts_at)
        sales_start = Event._require_aware("sales_start", sales_start)
        sales_end = Event._require_aware("sales_end", sales_end)
        if sales_start >= sales_end:
            raise ValueError("sales_start must be before sales_end")

    @staticmethod
    def _require_aware(field: str, value: datetime | None) -> datetime:
        if value is None:
            raise ValueError(f"{field} is required and should be datetime")
        if value.tzinfo is None:
            raise ValueError(f"{field} must be timezone-aware")
        return value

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

    @property
    def seats(self) -> dict[str, Seat]:
        return self._seats

    @property
    def categories(self) -> list[Category]:
        return self._categories

    def find_seat(self, label: str) -> Seat:
        seat = self._seats.get(label)
        if seat is None:
            raise SeatNotFoundError(f"seat {label} not found")
        return seat

    def book_seat(self, label: str, customer: str, now: datetime) -> None:
        if now.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        self._check_sales_open(now)
        self.find_seat(label).book(customer)

    def _check_sales_open(self, now: datetime) -> None:
        # BR-6: tickets can only be held or bought while sales_start <= now < sales_end
        if now < self.sales_start:
            raise SalesClosedError(f"sales open at {self.sales_start.isoformat()}")
        if now >= self.sales_end:
            raise SalesClosedError("sales closed")

    def hold_seat(self, label: str, customer: str) -> Hold:
        now = self._clock.now()
        self._check_sales_open(now)
        self._check_ticket_limit(customer, 1, now)
        return self.find_seat(label).hold(customer, now)

    def hold_seats(self, labels: list[str], customer: str) -> Booking:
        # Order of checks (first match wins):
        # 1. empty  2. duplicates  3. sales window  4. ticket limit
        # 5. unknown seat  6. availability
        if not labels:
            raise ValueError("seat label is required")
        self._check_duplicate_labels(labels)
        now = self._clock.now()
        self._check_sales_open(now)
        self._check_ticket_limit(customer, len(labels), now)
        seats = [self.find_seat(label) for label in labels]
        for seat in seats:
            seat.ensure_holdable(customer, now)
        holds = tuple(seat.hold(customer, now) for seat in seats)
        price = price_order([hold.price for hold in holds], None, now)
        return Booking(customer, holds, now + HOLD_DURATION, price)

    @staticmethod
    def _check_duplicate_labels(labels: list[str]) -> None:
        seen: set[str] = set()
        for label in labels:
            if label in seen:
                raise DuplicateSeatError(f"seat {label} is duplicated")
            seen.add(label)

    def _check_ticket_limit(self, customer: str, requested: int, now: datetime) -> None:
        active = self._count_active_holds(customer, now)
        if active + requested > MAX_TICKET_LIMIT:
            raise TicketLimitExceededError(
                f"limit is {MAX_TICKET_LIMIT} tickets per customer; "
                f"{active} held, {requested} requested"
            )

    def _count_active_holds(self, customer: str, now: datetime) -> int:
        return sum(seat.is_held_by(customer, now) for seat in self._seats.values())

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
                if label not in self._seats:
                    raise SeatNotFoundError(
                        f"category {category.name} names unknown seat {label}"
                    )
                if label in covered:
                    raise DuplicateSeatCategoryError(
                        f"seat {label} is in more than one category"
                    )
                covered.add(label)
                self._seats[label]._assign_category(category)
        missing = sorted(set(self._seats) - covered)
        if missing:
            raise UncategorisedSeatError(f"seats without a category: {missing}")

    def price_for(self, label: str) -> Money:
        return self.find_seat(label).price

    def _find_category(self, name: str) -> Category:
        for category in self._categories:
            if category.name == name:
                return category
        raise CategoryNotFoundError(f"category {name} is invalid")

    def get_category_price(self, name: str) -> Money:
        return self._find_category(name).price

    def set_category_price(self, name: str, price: Money) -> None:
        if not isinstance(price, Money):
            raise TypeError(f"price {price} must be a Money")
        self._find_category(name)._change_price(price)

    def _is_redeemable(self, code: str, customer: str) -> bool:
        redeemed_by_customer = self._redeemed.get(customer, [])
        return code not in redeemed_by_customer

    def _count_code_usage(self, code: str) -> int:
        used_codes = []
        for i in self._redeemed.values():
            used_codes.extend(i)
        return Counter(used_codes).get(code, 0)

    def redeem_code(self, code: str, customer: str) -> DiscountCode:
        # Order of checks (first match wins):
        # 1. not found  2. expired  3. already used by this customer  4. used up
        # A customer who already used a code is told ALREADY_USED even if the code
        # is now used up, because that reason is more specific to them.
        discount_code: DiscountCode | None = self._discount_codes.get(code)
        if not discount_code:
            raise DiscountRejectedError(reason=RejectionReason.NOT_FOUND)
        if discount_code.expires_at and self._clock.now() >= discount_code.expires_at:
            raise DiscountRejectedError(reason=RejectionReason.EXPIRED)

        if not self._is_redeemable(discount_code.label, customer):
            raise DiscountRejectedError(reason=RejectionReason.ALREADY_USED)

        if discount_code.is_exhausted(self._count_code_usage(discount_code.label)):
            raise DiscountRejectedError(reason=RejectionReason.USED_UP)

        self._redeemed.setdefault(customer, [])
        self._redeemed[customer].append(discount_code.label)
        return discount_code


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
