from typing import Any

import pytest

from event_booking.adapters.orm.models import SeatModel
from event_booking.adapters.unit_of_work import DjangoUnitOfWork
from event_booking.domain.clock import Clock
from event_booking.domain.event import Event
from event_booking.domain.repository import EventRepository
from event_booking.domain.seat import SeatStatus
from event_booking.service_layer.services import BookingService
from tests.support.data import ALICE

HELD = ["A3", "A4", "A5"]


def _held_labels(clock: Clock, event: Event) -> list[str]:
    with DjangoUnitOfWork(clock) as reader:
        loaded = reader.events.get(event.id)
    return [s.label for s in loaded.seats.values() if s.status == SeatStatus.HELD]


def test_t11_1_hold_commits(
    event: Event, postgres_repo: EventRepository, clock: Clock
) -> None:
    repo = postgres_repo
    repo.add(event)

    BookingService(DjangoUnitOfWork(clock)).hold(event.id, ["A3", "A4", "A5"], ALICE)

    with DjangoUnitOfWork(clock) as reader:
        loaded = reader.events.get(event.id)

        for label in ["A3", "A4", "A5"]:
            seat = loaded.find_seat(label)
            assert seat.status == SeatStatus.HELD
            assert seat.owner == ALICE, label
        assert loaded.find_seat("A6").status == SeatStatus.FREE


def test_t11_2_hold_rolls_back_on_error(
    event: Event,
    postgres_repo: EventRepository,
    clock: Clock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    postgres_repo.add(event)  # seed BEFORE patching
    real = SeatModel.objects.update_or_create

    def fail_on_a5(*args: Any, **kwargs: Any) -> Any:
        if kwargs.get("label") == "A5":  # A3 and A4 are already written
            raise RuntimeError("database died after 2 of 3 seats")
        return real(*args, **kwargs)

    monkeypatch.setattr(SeatModel.objects, "update_or_create", fail_on_a5)

    with pytest.raises(RuntimeError):
        BookingService(DjangoUnitOfWork(clock)).hold(event.id, HELD, ALICE)

    monkeypatch.undo()  # so the read-back uses the real method
    assert _held_labels(clock, event) == []


def test_t11_3_leaving_without_commit_rolls_back(
    event: Event, postgres_repo: EventRepository, clock: Clock
) -> None:
    postgres_repo.add(event)

    with DjangoUnitOfWork(clock) as uow:
        loaded = uow.events.get(event.id)
        loaded.hold_seats(HELD, ALICE)
        uow.events.add(loaded)
        # no uow.commit()

    assert _held_labels(clock, event) == []
