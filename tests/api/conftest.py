from uuid import uuid4

import pytest
from rest_framework.test import APIClient

from event_booking.adapters.repository import DjangoEventRepository
from event_booking.domain.event import Event
from tests.support.clock import FakeClock
from tests.support.types import EventFactory


@pytest.fixture
def api_client(db: None) -> APIClient:
    return APIClient()


# Arrange below the API (domain + repository), act and assert through HTTP.
# POST /events can only make drafts, so it cannot build a published event.
@pytest.fixture
def api_event(db: None, make_event: EventFactory, clock: FakeClock) -> Event:
    event = make_event()
    event.publish()
    DjangoEventRepository(clock).add(event)
    return event


@pytest.fixture
def api_draft_event(db: None, make_event: EventFactory, clock: FakeClock) -> Event:
    event = make_event(id=uuid4(), name="Unannounced Gig")
    DjangoEventRepository(clock).add(event)
    return event
