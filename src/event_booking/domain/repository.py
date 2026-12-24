from typing import Protocol
from uuid import UUID

from event_booking.domain.event import Event


class EventRepository(Protocol):
    def add(self, event: Event) -> None: ...

    def get(self, event_id: UUID) -> Event:
        """Raises EventNotFoundError if no event has this id."""

    def list(self) -> list[Event]: ...
