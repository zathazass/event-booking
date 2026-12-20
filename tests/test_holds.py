from collections.abc import Callable
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from event_booking.domain.errors import (
    AlreadyHeldError,
    DuplicateSeatError,
    SalesClosedError,
    SeatUnavailableError,
    TicketLimitExceededError,
)
from event_booking.domain.event import Event
from event_booking.domain.money import Money
from tests.support.clock import FakeClock
from tests.support.data import (
    ALICE,
    BOB,
    EVENT_SALES_END,
    EVENT_SALES_START,
    HOLD_DURATION,
)
from tests.support.snapshots import snapshot_event


def test_t3_2_hold_returns_expiry_time(event: Event) -> None:
    expires_at = event.hold_seat("A1", ALICE).expires_at

    assert expires_at == EVENT_SALES_START + HOLD_DURATION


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
    assert expires_at == EVENT_SALES_START + 2 * HOLD_DURATION


def test_t3_5_cannot_extend_by_holding_again(event: Event, clock: FakeClock) -> None:
    expires_at = event.hold_seat("A1", ALICE).expires_at
    clock.advance(minutes=8)

    with pytest.raises(AlreadyHeldError, match="already held"):
        event.hold_seat("A1", ALICE)

    seat = event.find_seat("A1")
    assert seat.owner == ALICE
    assert seat.expires_at == expires_at
    assert expires_at == EVENT_SALES_START + HOLD_DURATION


def test_t4_5_price_locked_at_hold(event: Event) -> None:
    alice_hold = event.hold_seat("A3", ALICE)

    event.set_category_price("REGULAR", Money(Decimal("1200.00"), "INR"))
    bob_hold = event.hold_seat("A4", BOB)

    assert alice_hold.price == Money(Decimal("1000.00"), "INR")
    assert bob_hold.price == Money(Decimal("1200.00"), "INR")
    assert event.price_for("A3") == Money(Decimal("1200.00"), "INR")


def test_t6_1_hold_three_seats(event: Event) -> None:
    booking = event.hold_seats(["A3", "A4", "A5"], ALICE)

    assert booking.seat_labels == ("A3", "A4", "A5")
    assert booking.customer == ALICE
    assert booking.price.tickets == Money(Decimal("3000.00"), "INR")
    assert booking.price.fees == Money(Decimal("150.00"), "INR")
    assert booking.price.total == Money(Decimal("3150.00"), "INR")
    for label in ("A3", "A4", "A5"):
        assert event.find_seat(label).owner == ALICE


def test_booking_expires_ten_minutes_after_hold(event: Event) -> None:
    booking = event.hold_seats(["A3", "A4"], ALICE)

    assert booking.expires_at == EVENT_SALES_START + HOLD_DURATION


def test_t6_2_all_or_nothing(event: Event) -> None:
    event.hold_seat("A4", BOB)
    before = snapshot_event(event)

    with pytest.raises(SeatUnavailableError, match="A4"):
        event.hold_seats(["A3", "A4", "A5"], ALICE)

    assert snapshot_event(event) == before
    assert event.find_seat("A3").is_free
    assert event.find_seat("A5").is_free


def test_t6_3_six_ticket_limit_counts_active_holds(event: Event) -> None:
    event.hold_seats(["A3", "A4", "A5", "A6"], ALICE)
    before = snapshot_event(event)

    with pytest.raises(TicketLimitExceededError, match="6 tickets"):
        event.hold_seats(["A7", "A8", "A9"], ALICE)

    assert snapshot_event(event) == before
    second = event.hold_seats(["A7", "A8"], ALICE)
    assert second.seat_labels == ("A7", "A8")


def test_ticket_limit_single_request_over_six_refused(event: Event) -> None:
    with pytest.raises(TicketLimitExceededError, match="6 tickets"):
        event.hold_seats(["A3", "A4", "A5", "A6", "A7", "A8", "A9"], ALICE)


def test_ticket_limit_is_per_customer(event: Event) -> None:
    event.hold_seats(["A3", "A4", "A5", "A6", "A7", "A8"], ALICE)

    bob_holds = event.hold_seats(["A9", "A10"], BOB)

    assert bob_holds.seat_labels == ("A9", "A10")


def test_t6_4_expired_holds_do_not_count(event: Event, clock: FakeClock) -> None:
    event.hold_seats(["A3", "A4", "A5", "A6", "A7", "A8"], ALICE)
    clock.advance(minutes=11)

    later = event.hold_seats(["A1", "A2", "A9", "A10"], ALICE)

    assert later.seat_labels == ("A1", "A2", "A9", "A10")


def test_ticket_limit_frees_up_exactly_at_hold_expiry(
    event: Event, clock: FakeClock
) -> None:
    event.hold_seats(["A3", "A4", "A5", "A6", "A7", "A8"], ALICE)
    clock.advance(minutes=10)

    later = event.hold_seats(["A9"], ALICE)

    assert later.seat_labels == ("A9",)


def test_ticket_limit_hold_still_counts_one_second_before_expiry(
    event: Event, clock: FakeClock
) -> None:
    event.hold_seats(["A3", "A4", "A5", "A6", "A7", "A8"], ALICE)
    clock.advance(minutes=9, seconds=59)

    with pytest.raises(TicketLimitExceededError, match="6 tickets"):
        event.hold_seats(["A9"], ALICE)


def test_ticket_limit_applies_to_single_seat_hold(event: Event) -> None:
    event.hold_seats(["A3", "A4", "A5", "A6", "A7", "A8"], ALICE)
    before = snapshot_event(event)

    with pytest.raises(TicketLimitExceededError, match="6 tickets"):
        event.hold_seat("A9", ALICE)

    assert snapshot_event(event) == before


def test_t6_5_duplicate_seat_in_request_rejected(event: Event) -> None:
    with pytest.raises(DuplicateSeatError, match="A3"):
        event.hold_seats(["A3", "A4", "A3"], ALICE)


def test_t6_6_empty_request_rejected(event: Event) -> None:
    with pytest.raises(ValueError, match="seat label is required"):
        event.hold_seats([], ALICE)


HoldCall = Callable[[Event], object]
HOLD_ONE: HoldCall = lambda e: e.hold_seat("A1", ALICE)  # noqa: E731
HOLD_MANY: HoldCall = lambda e: e.hold_seats(["A1", "A2"], ALICE)  # noqa: E731


@pytest.mark.parametrize("hold", [HOLD_ONE, HOLD_MANY], ids=["single", "multi"])
@pytest.mark.parametrize(
    ("moment", "match"),
    [
        pytest.param(
            EVENT_SALES_START - timedelta(seconds=1), "sales open", id="before_start"
        ),
        pytest.param(EVENT_SALES_END, "sales closed", id="at_end"),
    ],
)
def test_hold_outside_sales_window_rejected(
    event: Event, clock: FakeClock, hold: HoldCall, moment: datetime, match: str
) -> None:
    clock.set(moment)
    before = snapshot_event(event)

    with pytest.raises(SalesClosedError, match=match):
        hold(event)

    assert snapshot_event(event) == before


@pytest.mark.parametrize("hold", [HOLD_ONE, HOLD_MANY], ids=["single", "multi"])
def test_hold_allowed_one_second_before_sales_end(
    event: Event, clock: FakeClock, hold: HoldCall
) -> None:
    clock.set(EVENT_SALES_END - timedelta(seconds=1))

    hold(event)

    assert event.find_seat("A1").owner == ALICE
