from types import TracebackType

from event_booking.adapters.repository import InMemoryEventRepository


class FakeUnitOfWork:
    """A unit of work for unit tests: no database, records whether commit() ran."""

    def __init__(self) -> None:
        self.events = InMemoryEventRepository()
        self.committed = False
        self.rolled_back = False

    def __enter__(self) -> FakeUnitOfWork:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if not self.committed:
            self.rollback()

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        self.rolled_back = True
