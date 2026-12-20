from uuid import UUID

import pytest

from event_booking.errors import EventNotFoundError
from event_booking.event import Event
from event_booking.repository import EventRepository
from tests.support.snapshots import snapshot_event
from tests.support.types import EventFactory


def test_t8_1_add_then_get(event: Event, repo: EventRepository) -> None:
    repo.add(event)
    repo_event = repo.get(event.id)
    loaded = snapshot_event(repo_event)

    assert repo_event.name == event.name
    assert repo_event.id == event.id
    assert loaded == snapshot_event(event)


def test_get_returns_the_event_with_that_id(
    make_event: EventFactory, repo: EventRepository
) -> None:
    jazz = make_event()
    rock = make_event(
        id=UUID("5f0c8a52-1d4e-4c8e-9a7b-2b6f3e9d1c40"), name="Rock Night"
    )
    repo.add(jazz)
    repo.add(rock)

    assert repo.get(jazz.id).name == "Jazz Night"
    assert repo.get(rock.id).name == "Rock Night"


def test_t8_2_get_unknown_id(event: Event, repo: EventRepository) -> None:
    repo.add(event)
    unknown_event_id = UUID("5f0c8a52-1d4e-4c8e-9a7b-2b6f3e9d1c40")
    with pytest.raises(EventNotFoundError, match="not found"):
        repo.get(unknown_event_id)
