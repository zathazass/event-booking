from event_booking.adapters.repository import EventRepository
from event_booking.adapters.unit_of_work import DjangoUnitOfWork
from event_booking.domain.clock import Clock
from event_booking.domain.event import Event, SeatStatus
from event_booking.service_layer.services import BookingService
from tests.support.data import ALICE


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
