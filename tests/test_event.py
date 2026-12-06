from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from event_booking.errors import (
    AlreadyHeldError,
    CurrencyMismatchError,
    DuplicateSeatError,
    SalesClosedError,
    SeatNotFoundError,
    SeatUnavailableError,
)
from event_booking.event import Event
from event_booking.money import Money
from tests.conftest import EventFactory
from tests.support.clock import FakeClock
from tests.support.data import (
    ALICE,
    BOB,
    BOOKING_TIME,
    EVENT_SALES_CLOSE,
    EVENT_SALES_OPEN,
    HOLD_DURATION,
)
from tests.support.snapshots import snapshot_event


def test_t1_1_new_event_has_10_seats(event: Event) -> None:
    assert len(event.seats) == 10


def test_t1_2_all_seats_start_free(event: Event) -> None:
    assert all(seat.is_free for seat in event.seats)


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
    expires_at = event.hold_seat("A1", ALICE)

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

    expires_at = event.hold_seat("A1", BOB)

    assert event.find_seat("A1").owner == BOB
    assert expires_at == EVENT_SALES_OPEN + 2 * HOLD_DURATION


def test_t3_5_cannot_extend_by_holding_again(event: Event, clock: FakeClock) -> None:
    expires_at = event.hold_seat("A1", ALICE)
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
