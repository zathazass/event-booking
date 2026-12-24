from dataclasses import fields
from datetime import datetime
from decimal import Decimal

from event_booking.service_layer.services import BookingService, HoldResult
from tests.support.data import ALICE, EVENT_ID, EVENT_SALES_START, HOLD_DURATION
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
