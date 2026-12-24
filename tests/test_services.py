from dataclasses import fields
from datetime import datetime
from decimal import Decimal

import pytest

from event_booking.domain.errors import SeatUnavailableError
from event_booking.domain.event import SeatStatus
from event_booking.service_layer.services import BookingService, HoldResult
from tests.support.data import ALICE, BOB, EVENT_ID, EVENT_SALES_START, HOLD_DURATION
from tests.support.fakes import FakeUnitOfWork

PLAIN_TYPES = (str, int, Decimal, datetime, tuple)


def test_t11_5_service_returns_plain_data(uow: FakeUnitOfWork) -> None:
    service = BookingService(uow)

    held = service.hold(EVENT_ID, ["A3", "A4", "A5"], ALICE)

    assert isinstance(held, HoldResult)
    for field in fields(held):
        value = getattr(held, field.name)
        assert isinstance(value, PLAIN_TYPES), f"{field.name} is {type(value).__name__}"
    assert held.seat_labels == ("A3", "A4", "A5")
    assert all(isinstance(label, str) for label in held.seat_labels)
    assert held.total == Decimal("3150.00")
    assert held.currency == "INR"
    assert held.expires_at == EVENT_SALES_START + HOLD_DURATION


def test_t11_4_service_with_fake_uow(uow: FakeUnitOfWork) -> None:
    BookingService(uow).hold(EVENT_ID, ["A3", "A4", "A5"], ALICE)

    assert uow.committed is True
    saved = uow.events.get(EVENT_ID)
    for label in ["A3", "A4", "A5"]:
        assert saved.find_seat(label).is_held_by(ALICE, EVENT_SALES_START), label
    assert saved.find_seat("A6").status == SeatStatus.FREE


def test_t11_4_service_does_not_commit_when_domain_refuses(
    uow: FakeUnitOfWork,
) -> None:
    # set up directly, NOT via the service
    uow.events.get(EVENT_ID).hold_seats(["A3"], BOB)

    with pytest.raises(SeatUnavailableError):
        BookingService(uow).hold(EVENT_ID, ["A3", "A4", "A5"], ALICE)

    assert uow.committed is False
    assert uow.rolled_back is True
