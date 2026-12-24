from datetime import datetime
from uuid import UUID

import pytest

from event_booking.domain.errors import EventNotFoundError
from event_booking.domain.event import Event
from event_booking.domain.repository import EventRepository
from tests.support.data import ALICE, EVENT_SALES_START, HOLD_DURATION, IST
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


def test_t8_3_list_sorted_by_start(
    make_event: EventFactory, repo: EventRepository
) -> None:
    jazz = make_event()  # 31 Dec 20:00 (latest)
    rock = make_event(
        id=UUID("5f0c8a52-1d4e-4c8e-9a7b-2b6f3e9d1c40"),
        name="Rock Night",
        starts_at=datetime(2026, 12, 30, 20, 0, tzinfo=IST),
    )
    blues = make_event(
        id=UUID("a3e1b7c4-6f2d-4e9a-8b5c-0d7f1e2a9c63"),
        name="Blues Night",
        starts_at=datetime(2026, 12, 29, 20, 0, tzinfo=IST),
    )
    # Neither insertion order nor its reverse is sorted, so only real sorting passes.
    repo.add(rock)
    repo.add(jazz)
    repo.add(blues)

    events = repo.list()

    assert [e.name for e in events] == ["Blues Night", "Rock Night", "Jazz Night"]


def test_t8_4_saved_hold_survives_reload(event: Event, repo: EventRepository) -> None:
    # In memory, get() returns the very same object, so this cannot fail here.
    # It matters for the Postgres repository (Day 9), which rebuilds the event
    # from table rows and could lose the owner or the expiry.
    event.hold_seat("A3", ALICE)
    repo.add(event)

    loaded = repo.get(event.id)

    a3 = loaded.find_seat("A3")
    assert not a3.is_free
    assert a3.owner == ALICE
    assert a3.expires_at == EVENT_SALES_START + HOLD_DURATION


def test_new_event_is_saved_as_draft(event: Event, repo: EventRepository) -> None:
    repo.add(event)

    assert repo.get(event.id).is_draft is True


def test_published_event_stays_published_after_reload(
    event: Event, repo: EventRepository
) -> None:
    event.publish()

    repo.add(event)

    assert repo.get(event.id).is_draft is False


def test_publishing_a_saved_draft_is_saved(event: Event, repo: EventRepository) -> None:
    repo.add(event)
    loaded = repo.get(event.id)
    loaded.publish()

    repo.add(loaded)

    assert repo.get(event.id).is_draft is False


def test_list_keeps_each_events_status(
    make_event: EventFactory, repo: EventRepository
) -> None:
    jazz = make_event()
    rock = make_event(
        id=UUID("5f0c8a52-1d4e-4c8e-9a7b-2b6f3e9d1c40"), name="Rock Night"
    )
    jazz.publish()

    repo.add(jazz)
    repo.add(rock)

    assert {e.name: e.is_draft for e in repo.list()} == {
        "Jazz Night": False,
        "Rock Night": True,
    }
