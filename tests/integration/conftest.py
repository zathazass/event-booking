import pytest

from event_booking.adapters.repository import DjangoEventRepository
from event_booking.domain.repository import EventRepository
from tests.support.clock import FakeClock


@pytest.fixture
def postgres_repo(request: pytest.FixtureRequest, clock: FakeClock) -> EventRepository:
    request.getfixturevalue("db")
    return DjangoEventRepository(clock)
