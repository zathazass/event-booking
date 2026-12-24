import pytest

from event_booking.adapters.repository import DjangoEventRepository
from event_booking.domain.repository import EventRepository
from tests.support.clock import FakeClock


@pytest.fixture
def postgres_repo(db: None, clock: FakeClock) -> EventRepository:
    # "db" as a parameter (not getfixturevalue) so the test database is set up first
    return DjangoEventRepository(clock)
