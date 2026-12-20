from typing import Protocol
from uuid import UUID

from event_booking.event import Event


class EventRepository(Protocol):
    def add(self, event: Event) -> None: ...

    def get(self, event_id: UUID) -> Event: ...

    def list(self) -> list[Event]: ...


class InMemoryEventRepository:
    def __init__(self) -> None:
        self._events: dict[UUID, Event] = {}

    def add(self, event: Event) -> None:
        self._events[event.id] = event

    def get(self, event_id: UUID) -> Event:
        return self._events[event_id]

    def list(self) -> list[Event]:
        raise NotImplementedError
