from typing import Protocol
from uuid import UUID

from event_booking.domain.errors import EventNotFoundError
from event_booking.domain.event import Event


class EventRepository(Protocol):
    def add(self, event: Event) -> None: ...

    def get(self, event_id: UUID) -> Event:
        """Raises EventNotFoundError if no event has this id."""

    def list(self) -> list[Event]: ...


class InMemoryEventRepository:
    def __init__(self) -> None:
        self._events: dict[UUID, Event] = {}

    def add(self, event: Event) -> None:
        self._events[event.id] = event

    def get(self, event_id: UUID) -> Event:
        if event_id not in self._events:
            raise EventNotFoundError(f"event {event_id} not found")
        return self._events[event_id]

    def list(self) -> list[Event]:
        return sorted(self._events.values(), key=lambda x: x.starts_at)
