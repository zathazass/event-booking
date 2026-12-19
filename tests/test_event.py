from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from event_booking.errors import (
    AlreadyHeldError,
    CurrencyMismatchError,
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
from event_booking.event import Category, DiscountCode, Event, price_order
from event_booking.money import Money
from event_booking.pricing_strategy import (
    FlatStrategy,
    PercentStrategy,
)
from tests.conftest import EventFactory
from tests.support.clock import FakeClock
from tests.support.data import (
    ALICE,
    BIG5000,
    BOB,
    BOOKING_TIME,
    EARLY_BIRD,
    EARLY_BIRD_CUTOFF,
    EVENT_SALES_CLOSE,
    EVENT_SALES_OPEN,
    FIRST_FREE,
    FREE,
    HOLD_DURATION,
    REGULAR_CATEGORY_NAME,
    SAVE10,
    VIP_CATEGORY_NAME,
)
from tests.support.snapshots import snapshot_event


def test_t1_1_new_event_has_10_seats(event: Event) -> None:
    assert len(event.seats) == 10


def test_t1_2_all_seats_start_free(event: Event) -> None:
    assert all(seat.is_free for seat in event.seats.values())


def test_t1_3_duplicate_seat_label_rejected(make_event: EventFactory) -> None:
    with pytest.raises(DuplicateSeatError, match="A1"):
        make_event(seat_labels=["A1", "A1"])


def test_t1_4_find_existing_seat(event: Event) -> None:
    assert event.find_seat("A3").label == "A3"


def test_t1_4_find_missing_seat_raises(event: Event) -> None:
    with pytest.raises(SeatNotFoundError, match="Q3"):
        event.find_seat("Q3")


def test_t1_5_empty_name_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="name"):
        make_event(name="")


def test_t1_5_blank_name_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="name"):
        make_event(name="   ")


def test_t1_5_missing_start_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="starts_at"):
        make_event(starts_at=None)


def test_t1_5_naive_start_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        make_event(starts_at=datetime(2026, 12, 1, 10, 0))


def test_t2_0_missing_sales_open_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="sales_open"):
        make_event(sales_open=None)


def test_t2_0_naive_sales_open_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        make_event(sales_open=datetime(2026, 12, 1, 10, 0))


def test_t2_0_missing_sales_close_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="sales_close"):
        make_event(sales_close=None)


def test_t2_0_naive_sales_close_rejected(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        make_event(sales_close=datetime(2026, 12, 31, 20, 0))


def test_t2_1_book_free_seat(make_event: EventFactory) -> None:
    event = make_event()

    event.book_seat("A1", ALICE, BOOKING_TIME)

    seat = event.find_seat("A1")
    assert not seat.is_free
    assert seat.owner == ALICE


def test_t2_2_book_taken_seat_raises(make_event: EventFactory) -> None:
    event = make_event()

    event.book_seat("A1", ALICE, BOOKING_TIME)

    with pytest.raises(SeatUnavailableError, match="A1"):
        event.book_seat("A1", BOB, BOOKING_TIME)

    assert event.find_seat("A1").owner == ALICE


def test_t2_3_failed_booking_changes_nothing(make_event: EventFactory) -> None:
    event = make_event()
    event.book_seat("A1", ALICE, BOOKING_TIME)
    before = snapshot_event(event)

    with pytest.raises(SeatUnavailableError, match="A1"):
        event.book_seat("A1", BOB, BOOKING_TIME)

    after = snapshot_event(event)

    assert before == after


def test_t2_4_cannot_book_before_sales_open(make_event: EventFactory) -> None:
    event = make_event()
    early = EVENT_SALES_OPEN - timedelta(seconds=1)

    with pytest.raises(SalesClosedError, match="sales open"):
        event.book_seat("A1", ALICE, early)


def test_book_seat_rejects_naive_now(make_event: EventFactory) -> None:
    event = make_event()
    naive_now = datetime(2026, 12, 1, 10, 0)

    with pytest.raises(ValueError, match="timezone-aware"):
        event.book_seat("A1", ALICE, naive_now)


def test_t2_5_can_book_at_exact_sales_start(make_event: EventFactory) -> None:
    event = make_event()
    seat = event.find_seat("A1")

    event.book_seat("A1", ALICE, EVENT_SALES_OPEN)

    assert seat.owner == ALICE


def test_t2_6_cannot_book_at_sales_end(make_event: EventFactory) -> None:
    event = make_event()

    with pytest.raises(SalesClosedError, match="sales closed"):
        event.book_seat("A1", ALICE, EVENT_SALES_CLOSE)


def test_t3_2_hold_returns_expiry_time(event: Event) -> None:
    expires_at = event.hold_seat("A1", ALICE).expires_at

    assert expires_at == EVENT_SALES_OPEN + HOLD_DURATION


def test_t3_1_hold_blocks_other_customers(event: Event, clock: FakeClock) -> None:
    event.hold_seat("A1", ALICE)

    clock.advance(minutes=5)

    with pytest.raises(SeatUnavailableError, match="A1"):
        event.hold_seat("A1", BOB)


def test_t3_3_hold_active_one_second_before_expiry(
    event: Event, clock: FakeClock
) -> None:
    event.hold_seat("A1", ALICE)

    clock.advance(minutes=9, seconds=59)

    with pytest.raises(SeatUnavailableError, match="A1"):
        event.hold_seat("A1", BOB)


def test_t3_4_hold_expired_at_exact_expiry(event: Event, clock: FakeClock) -> None:
    event.hold_seat("A1", ALICE)
    clock.advance(minutes=10)

    expires_at = event.hold_seat("A1", BOB).expires_at

    assert event.find_seat("A1").owner == BOB
    assert expires_at == EVENT_SALES_OPEN + 2 * HOLD_DURATION


def test_t3_5_cannot_extend_by_holding_again(event: Event, clock: FakeClock) -> None:
    expires_at = event.hold_seat("A1", ALICE).expires_at
    clock.advance(minutes=8)

    with pytest.raises(AlreadyHeldError, match="already held"):
        event.hold_seat("A1", ALICE)

    seat = event.find_seat("A1")
    assert seat.owner == ALICE
    assert seat.expires_at == expires_at
    assert expires_at == EVENT_SALES_OPEN + HOLD_DURATION


def test_t4_2_money_rejects_float() -> None:
    with pytest.raises(TypeError, match="Decimal"):
        Money(0.1, "INR")  # type: ignore[arg-type]


def test_t4_2_money_accepts_decimal() -> None:
    money = Money(Decimal("0.1"), "INR")

    assert money.value == Decimal("0.1")
    assert money.currency == "INR"


def test_t4_3_money_addition_is_exact() -> None:
    paise_10 = Money(Decimal("0.10"), "INR")
    paise_20 = Money(Decimal("0.20"), "INR")
    paise_30 = Money(Decimal("0.30"), "INR")

    assert paise_10 + paise_20 == paise_30


def test_t4_3_money_raises_for_non_money_operands() -> None:
    with pytest.raises(TypeError, match="unsupported operand"):
        Money(Decimal("2"), "INR") + 5  # type: ignore[operator]


def test_t4_4_cannot_add_different_currencies() -> None:
    inr = Money(Decimal("100"), "INR")
    usd = Money(Decimal("100"), "USD")

    with pytest.raises(CurrencyMismatchError, match="INR"):
        _ = inr + usd


def test_t4_8_discount_rounds_half_up() -> None:
    amount = Money(Decimal("999"), "INR")

    assert amount.percentage(Decimal("12.5")) == Money(Decimal("124.88"), "INR")


def test_t4_8_percentage_rejects_non_decimal_percent() -> None:
    amount = Money(Decimal("999"), "INR")

    with pytest.raises(TypeError, match="Decimal"):
        amount.percentage(4.5)  # type: ignore[arg-type]


def test_event_raises_for_duplicate_category(
    make_event: EventFactory, vip_category: Category
) -> None:
    categories = [vip_category, vip_category]

    with pytest.raises(DuplicateCategoryError, match=VIP_CATEGORY_NAME):
        _ = make_event(categories=categories)


def test_event_raises_for_unknown_seats(
    make_event: EventFactory, vip_category: Category, regular_category: Category
) -> None:
    categories = [
        vip_category,
        regular_category,
        Category("Gold", Money(Decimal("1500.00"), "INR"), frozenset(["B1", "B2"])),
    ]
    with pytest.raises(SeatNotFoundError, match="unknown seat"):
        _ = make_event(categories=categories)


def test_event_raises_for_same_seat_repeated_in_different_categories(
    make_event: EventFactory, vip_category: Category, regular_category: Category
) -> None:
    categories = [
        vip_category,
        regular_category,
        Category("Gold", Money(Decimal("1500.00"), "INR"), frozenset(["A10"])),
    ]
    with pytest.raises(DuplicateSeatCategoryError, match="more than one"):
        _ = make_event(categories=categories)


def test_event_assigns_categories_to_seats(
    make_event: EventFactory, vip_category: Category, regular_category: Category
) -> None:
    categories = [vip_category, regular_category]

    event = make_event(categories=categories)

    seat_category = event.find_seat("A1").category
    assert seat_category is not None
    assert seat_category.name == VIP_CATEGORY_NAME


def test_event_raises_for_unassigned_seat_categories(
    make_event: EventFactory, regular_category: Category
) -> None:
    categories = [regular_category]

    with pytest.raises(UncategorisedSeatError, match="without"):
        _ = make_event(categories=categories)


def test_event_sales_close_not_before_sales_open(make_event: EventFactory) -> None:
    with pytest.raises(ValueError, match="not before"):
        make_event(sales_open=EVENT_SALES_CLOSE, sales_close=EVENT_SALES_OPEN)


@pytest.mark.parametrize(
    ("label", "expected"), [("A1", Decimal("2000.00")), ("A3", Decimal("1000.00"))]
)
def test_t4_1_price_comes_from_category(
    event: Event, label: str, expected: Decimal
) -> None:
    assert event.price_for(label) == Money(expected, "INR")


def test_set_price_for_category_changes_its_price(event: Event) -> None:
    old_price = event.get_category_price(REGULAR_CATEGORY_NAME)
    event.set_category_price(REGULAR_CATEGORY_NAME, Money(Decimal("1200.00"), "INR"))

    assert old_price != event.get_category_price(REGULAR_CATEGORY_NAME)


def test_t4_5_price_locked_at_hold(event: Event) -> None:
    alice_hold = event.hold_seat("A3", ALICE)

    event.set_category_price("REGULAR", Money(Decimal("1200.00"), "INR"))
    bob_hold = event.hold_seat("A4", BOB)

    assert alice_hold.price == Money(Decimal("1000.00"), "INR")
    assert bob_hold.price == Money(Decimal("1200.00"), "INR")
    assert event.price_for("A3") == Money(Decimal("1200.00"), "INR")


def test_t4_6_money_subtract_returns_difference() -> None:
    hundred = Money(Decimal("100"), "INR")
    fifty = Money(Decimal("50"), "INR")
    assert hundred - fifty == fifty


def test_t4_6_money_subtract_rejects_different_currencies() -> None:
    hundred = Money(Decimal("100"), "INR")
    fifty = Money(Decimal("50"), "USD")
    with pytest.raises(CurrencyMismatchError, match="subtract"):
        _ = hundred - fifty


def test_t4_6_money_subtract_rejects_non_money() -> None:
    hundred = Money(Decimal("100"), "INR")
    fifty = 50
    with pytest.raises(TypeError, match="unsupported operand"):
        _ = hundred - fifty  # type: ignore[operator]


def test_t4_6_money_multiply_int_returns_money() -> None:
    fifty = Money(Decimal("50"), "INR")
    assert fifty * 2 == Money(Decimal("100"), "INR")


@pytest.mark.parametrize(
    "bad_factor",
    [
        pytest.param(Money(Decimal("50"), "INR"), id="money"),
        pytest.param(2.5, id="float"),
        pytest.param(True, id="bool"),
        pytest.param(Decimal("2"), id="decimal"),
    ],
)
def test_t4_6_money_mulitply_rejects_non_int(bad_factor: object) -> None:
    fifty = Money(Decimal("50"), "INR")

    with pytest.raises(TypeError, match="unsupported operand"):
        _ = fifty * bad_factor  # type: ignore[operator]


def test_money_greater_than_when_amount_is_larger() -> None:
    assert Money(Decimal("100"), "INR") > Money(Decimal("50"), "INR")


def test_money_not_greater_than_when_amount_is_smaller() -> None:
    assert not Money(Decimal("50"), "INR") > Money(Decimal("100"), "INR")


def test_money_not_greater_than_when_equal() -> None:
    assert not Money(Decimal("100"), "INR") > Money(Decimal("100"), "INR")


def test_money_greater_than_ignores_trailing_zeros() -> None:
    assert not Money(Decimal("100.00"), "INR") > Money(Decimal("100"), "INR")


def test_money_greater_than_rejects_different_currencies() -> None:
    with pytest.raises(CurrencyMismatchError, match="compare"):
        _ = Money(Decimal("100"), "INR") > Money(Decimal("1"), "USD")


def test_money_greater_than_rejects_non_money() -> None:
    with pytest.raises(TypeError, match="not supported"):
        _ = Money(Decimal("100"), "INR") > 50  # type: ignore[operator]


def test_t4_6_save10_discount(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")] * 2
    result = price_order(prices, SAVE10, now)

    assert result.tickets == Money(Decimal("2000.00"), "INR")
    assert result.discount == Money(Decimal("200.00"), "INR")
    assert result.fees == Money(Decimal("100.00"), "INR")
    assert result.total == Money(Decimal("1900.00"), "INR")


def test_t4_7_discount_never_negative(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")] * 3
    result = price_order(prices, BIG5000, now)

    assert result.tickets == Money(Decimal("3000.00"), "INR")
    assert result.discount == Money(Decimal("3000.00"), "INR")
    assert result.fees == Money(Decimal("150.00"), "INR")
    assert result.total == Money(Decimal("150.00"), "INR")


def test_t4_7_flat_discount_below_total_is_applied_fully(now: datetime) -> None:
    prices = [Money(Decimal("5001.00"), "INR")]
    result = price_order(prices, BIG5000, now)

    assert result.tickets == Money(Decimal("5001.00"), "INR")
    assert result.discount == Money(Decimal("5000.00"), "INR")
    assert result.fees == Money(Decimal("50.00"), "INR")
    assert result.total == Money(Decimal("51.00"), "INR")


def test_t4_7_full_percent_discount_still_charges_fee(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")]
    result = price_order(prices, FREE, now)

    assert result.tickets == Money(Decimal("1000.00"), "INR")
    assert result.discount == Money(Decimal("1000.00"), "INR")
    assert result.fees == Money(Decimal("50.00"), "INR")
    assert result.total == Money(Decimal("50.00"), "INR")


def test_price_order_without_code_has_zero_discount(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")] * 2

    result = price_order(prices, None, now)

    assert result.discount == Money(Decimal("0.00"), "INR")
    assert result.fees == Money(Decimal("100.00"), "INR")
    assert result.total == Money(Decimal("2100.00"), "INR")


def test_price_order_rejects_empty_ticket_list(now: datetime) -> None:
    with pytest.raises(ValueError, match="empty"):
        price_order([], None, now)


def test_price_order_rejects_mixed_currencies(now: datetime) -> None:
    prices = [Money(Decimal("1000"), "INR"), Money(Decimal("10"), "USD")]

    with pytest.raises(CurrencyMismatchError):
        price_order(prices, None, now)


def test_flat_discount_equal_to_tickets_total_is_not_capped_further(
    now: datetime,
) -> None:
    prices = [Money(Decimal("5000.00"), "INR")]

    result = price_order(prices, BIG5000, now)

    assert result.discount == Money(Decimal("5000.00"), "INR")
    assert result.total == Money(Decimal("50.00"), "INR")  # fee only


def test_partial_percent_discount(now: datetime) -> None:
    prices = [Money(Decimal("1000.00"), "INR")]

    result = price_order(prices, SAVE10, now)

    assert result.discount == Money(Decimal("100.00"), "INR")
    assert result.total == Money(Decimal("950.00"), "INR")


def test_t4_9_redeem_unknown_code_is_rejected(event: Event) -> None:
    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("NOPE", ALICE)
    assert exc_info.value.reason == RejectionReason.NOT_FOUND


def test_t4_9_redeem_expired_code_is_rejected(event: Event) -> None:
    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("EXPIRED5", ALICE)
    assert exc_info.value.reason == RejectionReason.EXPIRED


def test_t4_9_redeem_already_used_code_is_rejected(event: Event) -> None:
    event.redeem_code("ONEUSE", ALICE)

    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("ONEUSE", ALICE)
    assert exc_info.value.reason == RejectionReason.ALREADY_USED


def test_t4_9_redeem_used_up_code_is_rejected(event: Event) -> None:
    event.redeem_code("ONEUSE", ALICE)

    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("ONEUSE", BOB)
    assert exc_info.value.reason == RejectionReason.USED_UP


def test_t4_10_code_once_per_customer(event: Event) -> None:
    event.redeem_code("SAVE10", ALICE)
    event.redeem_code("SAVE10", BOB)

    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("SAVE10", ALICE)
    assert exc_info.value.reason == RejectionReason.ALREADY_USED


def test_t4_9_unlimited_discount_usage_max_uses_0(event: Event) -> None:
    event.redeem_code("SAVE10", ALICE)
    event.redeem_code("SAVE10", BOB)


def test_code_without_max_uses_is_unlimited(event: Event) -> None:
    for customer in ["c1@example.com", "c2@example.com", "c3@example.com"]:
        assert event.redeem_code("SAVE10", customer).label == "SAVE10"


@pytest.mark.parametrize(
    ("max_uses", "used", "expected"),
    [
        (None, 100, False),
        (0, 100, False),
        (1, 0, False),
        (1, 1, True),
        (3, 2, False),
        (3, 3, True),
    ],
)
def test_discount_code_is_exhausted(
    max_uses: int | None, used: int, expected: bool
) -> None:
    code = DiscountCode("X", PercentStrategy(Decimal("10")), max_uses=max_uses)

    assert code.is_exhausted(used) is expected


def test_t5_1_flat_strategy(event: Event, now: datetime) -> None:
    ticket_prices = [event.price_for("A3"), event.price_for("A4")]
    flat200 = DiscountCode("FLAT200", FlatStrategy(Decimal("200")))
    price = price_order(ticket_prices, flat200, now)

    assert price.tickets == Money(Decimal("2000"), "INR")
    assert price.discount == Money(Decimal("200"), "INR")
    assert price.total - price.fees == Money(Decimal("1800"), "INR")


def test_t5_2_percentage_strategy(event: Event, now: datetime) -> None:
    ticket_prices = [event.price_for("A3"), event.price_for("A4")]
    price = price_order(ticket_prices, SAVE10, now)

    assert price.discount == Money(Decimal("200"), "INR")


def test_t5_3_early_bird_before_cutoff(event: Event, clock: FakeClock) -> None:
    clock.set(EARLY_BIRD_CUTOFF - timedelta(minutes=1))
    ticket_prices = [event.price_for("A3")]
    price = price_order(ticket_prices, EARLY_BIRD, clock.now())

    assert price.discount == Money(Decimal("200"), "INR")
    assert price.tickets - price.discount == Money(Decimal("800"), "INR")


def test_t5_4_early_bird_at_cutoff(event: Event, clock: FakeClock) -> None:
    clock.set(EARLY_BIRD_CUTOFF)
    ticket_prices = [event.price_for("A3")]
    price = price_order(ticket_prices, EARLY_BIRD, clock.now())

    assert price.discount == Money(Decimal("0"), "INR")
    assert price.tickets - price.discount == Money(Decimal("1000"), "INR")


def test_t5_5_new_strategy_without_edits(event: Event, clock: FakeClock) -> None:
    ticket_prices = [event.price_for("A3")]
    price = price_order(ticket_prices, FIRST_FREE, clock.now())

    assert price.discount == Money(Decimal("1000"), "INR")


def test_t6_1_hold_three_seats(event: Event) -> None:
    alice_holds = event.hold_seat(["A3", "A4", "A5"], ALICE)

    assert len(alice_holds) == 3
    assert alice_holds.seat_label[0] == "A3"
    assert alice_holds.seat_label[1] == "A4"
    assert alice_holds.seat_label[2] == "A5"


def test_t6_2_all_or_nothing(event: Event) -> None:
    event.hold_seat(["A3", "A4", "A5"], ALICE)

    before = snapshot_event(event)
    with pytest.raises(SeatUnavailableError, match="A4"):
        event.hold_seat(["A6", "A4"], BOB)

    after = snapshot_event(event)

    assert before == after

    assert event.find_seat("A6").is_free


def test_t6_3_six_ticket_limit_counts_active_holds(event: Event) -> None:
    event.hold_seat(["A3", "A4", "A5", "A6"], ALICE)
    before = snapshot_event(event)

    with pytest.raises(TicketLimitExceededError, match="6 tickets"):
        event.hold_seat(["A7", "A8", "A9"], ALICE)

    assert snapshot_event(event) == before
    second = event.hold_seat(["A7", "A8"], ALICE)
    assert second.seat_label == ["A7", "A8"]


def test_ticket_limit_single_request_over_six_refused(event: Event) -> None:
    with pytest.raises(TicketLimitExceededError, match="6 tickets"):
        event.hold_seat(["A3", "A4", "A5", "A6", "A7", "A8", "A9"], ALICE)


def test_ticket_limit_is_per_customer(event: Event) -> None:
    event.hold_seat(["A3", "A4", "A5", "A6", "A7", "A8"], ALICE)

    bob_holds = event.hold_seat(["A9", "A10"], BOB)

    assert bob_holds.seat_label == ["A9", "A10"]


def test_t6_4_expired_holds_do_not_count(event: Event, clock: FakeClock) -> None:
    event.hold_seat(["A3", "A4", "A5", "A6", "A7", "A8"], ALICE)
    clock.advance(minutes=11)

    later = event.hold_seat(["A1", "A2", "A9", "A10"], ALICE)

    assert later.seat_label == ["A1", "A2", "A9", "A10"]


def test_ticket_limit_hold_expired_exactly_at_ten_minutes(
    event: Event, clock: FakeClock
) -> None:
    event.hold_seat(["A3", "A4", "A5", "A6", "A7", "A8"], ALICE)
    clock.advance(minutes=10)

    later = event.hold_seat(["A9"], ALICE)

    assert later.seat_label == ["A9"]


def test_ticket_limit_hold_still_counts_one_second_before_expiry(
    event: Event, clock: FakeClock
) -> None:
    event.hold_seat(["A3", "A4", "A5", "A6", "A7", "A8"], ALICE)
    clock.advance(minutes=9, seconds=59)

    with pytest.raises(TicketLimitExceededError, match="6 tickets"):
        event.hold_seat(["A9"], ALICE)


def test_t6_5_duplicate_seat_in_request(event: Event) -> None:
    with pytest.raises(DuplicateSeatError, match="A3"):
        event.hold_seat(["A3", "A4", "A3"], ALICE)


def test_t6_6_empty_request(event: Event) -> None:
    with pytest.raises(ValueError, match="seat label is required"):
        event.hold_seat([], ALICE)
