from dataclasses import fields, replace
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from event_booking.domain.errors import SeatUnavailableError
from event_booking.domain.money import Money
from event_booking.domain.seat import SeatStatus
from event_booking.service_layer.services import (
    BookingService,
    CategoryInput,
    CreateEvent,
    EventService,
    HoldResult,
)
from tests.support.clock import FakeClock
from tests.support.data import (
    ALICE,
    BOB,
    EVENT_ID,
    EVENT_SALES_END,
    EVENT_SALES_START,
    EVENT_STARTS_AT,
    HOLD_DURATION,
)
from tests.support.fakes import FakeUnitOfWork
from tests.support.types import EventFactory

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


ROCK_NIGHT = CreateEvent(
    name="Rock Night",
    venue="Open Air Theatre",
    starts_at=EVENT_STARTS_AT,
    sales_start=EVENT_SALES_START,
    sales_end=EVENT_SALES_END,
    seat_labels=("A1", "A2", "A3"),
    categories=(
        CategoryInput("VIP", Decimal("2000.00"), "INR", ("A1",)),
        CategoryInput("REGULAR", Decimal("1000.00"), "INR", ("A2", "A3")),
    ),
)


def test_create_event_saves_a_draft_and_commits(clock: FakeClock) -> None:
    uow = FakeUnitOfWork()

    created = EventService(uow, clock).create(ROCK_NIGHT)

    assert uow.committed is True
    saved = uow.events.get(created.id)
    assert saved.is_draft is True
    assert saved.name == "Rock Night"
    assert list(saved.seats) == ["A1", "A2", "A3"]
    assert saved.get_category_price("VIP") == Money(Decimal("2000.00"), "INR")
    assert saved.find_seat("A3").price == Money(Decimal("1000.00"), "INR")


def test_create_event_rejected_by_domain_saves_nothing(clock: FakeClock) -> None:
    uow = FakeUnitOfWork()
    empty_window = replace(ROCK_NIGHT, sales_end=ROCK_NIGHT.sales_start)

    with pytest.raises(ValueError, match="sales_start must be before sales_end"):
        EventService(uow, clock).create(empty_window)

    assert uow.committed is False
    assert uow.events.list() == []


def test_list_published_hides_drafts(
    uow: FakeUnitOfWork, make_event: EventFactory, clock: FakeClock
) -> None:
    # the uow fixture already holds one draft event (Jazz Night)
    rock = make_event(id=uuid4(), name="Rock Night")
    rock.publish()
    uow.events.add(rock)

    listed = EventService(uow, clock).list_published()

    assert [e.id for e in listed] == [rock.id]
