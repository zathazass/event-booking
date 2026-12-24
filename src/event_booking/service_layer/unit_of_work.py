from types import TracebackType
from typing import Protocol, Self

from event_booking.adapters.repository import EventRepository


class UnitOfWork(Protocol):
    @property
    def events(self) -> EventRepository: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...
