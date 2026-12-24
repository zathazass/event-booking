"""Seat.restore rebuilds saved seat state (used by repositories, Day 9)."""

from datetime import datetime

import pytest

from event_booking.domain.event import Seat, SeatStatus
from tests.support.data import ALICE, EVENT_SALES_START, HOLD_DURATION

EXPIRY = EVENT_SALES_START + HOLD_DURATION


@pytest.mark.parametrize(
    ("status", "owner", "expires_at", "is_free"),
    [
        pytest.param(SeatStatus.FREE, None, None, True, id="free"),
        pytest.param(SeatStatus.HELD, ALICE, EXPIRY, False, id="held"),
        pytest.param(SeatStatus.BOOKED, ALICE, None, False, id="booked"),
    ],
)
def test_restore_rebuilds_valid_state(
    status: SeatStatus, owner: str | None, expires_at: datetime | None, is_free: bool
) -> None:
    seat = Seat.restore("A3", status, owner, expires_at)

    assert seat.label == "A3"
    assert seat.status == status
    assert seat.owner == owner
    assert seat.expires_at == expires_at
    assert seat.is_free is is_free


@pytest.mark.parametrize(
    ("status", "owner", "expires_at"),
    [
        pytest.param(SeatStatus.FREE, ALICE, EXPIRY, id="free_with_owner_and_expiry"),
        pytest.param(SeatStatus.FREE, ALICE, None, id="free_with_owner"),
        pytest.param(SeatStatus.FREE, None, EXPIRY, id="free_with_expiry"),
        pytest.param(SeatStatus.HELD, None, EXPIRY, id="held_without_owner"),
        pytest.param(SeatStatus.HELD, ALICE, None, id="held_without_expiry"),
        pytest.param(SeatStatus.BOOKED, None, None, id="booked_without_owner"),
        pytest.param(SeatStatus.BOOKED, ALICE, EXPIRY, id="booked_with_expiry"),
    ],
)
def test_restore_rejects_impossible_state(
    status: SeatStatus, owner: str | None, expires_at: datetime | None
) -> None:
    with pytest.raises(ValueError, match="invalid seat state"):
        Seat.restore("A3", status, owner, expires_at)
