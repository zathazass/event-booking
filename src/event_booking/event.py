from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum

from event_booking.clock import Clock
from event_booking.errors import (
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
from event_booking.money import Money
from event_booking.pricing_strategy import (
    PricingStrategy,
)

# from event_booking.money import Money

HOLD_DURATION = timedelta(minutes=10)
BOOKING_FEE = Decimal("50.00")
MAX_TICKET_LIMIT = 6


@dataclass(frozen=True)
class Hold:
    seat_label: list[str]
    customer: str
    price: Money
    expires_at: datetime

    def __len__(self) -> int:
        return len(self.seat_label)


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
        return Hold([self.label], customer, price, expires_at)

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
        discount_codes: list[DiscountCode],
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
        self._discount_codes = {c.label: c for c in discount_codes}
        self._redeemed: dict[str, list[str]] = {}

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

    def hold_seat(self, label: str | list[str], customer: str) -> Hold:
        if not label:
            raise ValueError("seat label is required")
        if isinstance(label, str):
            return self.find_seat(label).hold(customer, self._clock.now())
        seen: set[str] = set()
        for i in label:
            if i in seen:
                raise DuplicateSeatError(f"seat {i} is duplicated")
            seen.add(i)
        now = self._clock.now()
        active = self._count_active_holds(customer, now)
        if active + len(label) > MAX_TICKET_LIMIT:
            raise TicketLimitExceededError(
                f"limit is {MAX_TICKET_LIMIT} tickets per customer; "
                f"{active} held, {len(label)} requested"
            )
        seats = [self.find_seat(lbl) for lbl in label]
        for seat in seats:
            seat.ensure_holdable(customer, now)
        holds = [seat.hold(customer, now) for seat in seats]
        zero = Money(Decimal("0"), holds[0].price.currency)
        expires_at = holds[0].expires_at
        return Hold(
            [i.seat_label[0] for i in holds],
            customer,
            sum([i.price for i in holds], start=zero),
            expires_at,
        )

    def _count_active_holds(self, customer: str, now: datetime) -> int:
        return sum(seat.is_held_by(customer, now) for seat in self.seats.values())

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
        raise CategoryNotFoundError(f"category {name} is invalid")

    def get_category_price(self, name: str) -> Money:
        return self._find_category(name).price

    def set_category_price(self, name: str, price: Money) -> None:
        if not isinstance(price, Money):
            raise TypeError(f"price {price} must be a Money")
        self._find_category(name).price = price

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


class DiscountKind(Enum):
    PERCENT = "percent"
    FLAT = "flat"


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
