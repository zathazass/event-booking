from types import TracebackType

from django.db import transaction

from event_booking.adapters.repository import DjangoEventRepository
from event_booking.domain.clock import Clock


class DjangoUnitOfWork:
    def __init__(self, clock: Clock) -> None:
        self.committed = False
        self.events = DjangoEventRepository(clock)
        self._atomic: transaction.Atomic | None = None

    def __enter__(self) -> DjangoUnitOfWork:
        self.committed = False
        self._atomic = transaction.atomic()
        self._atomic.__enter__()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if not self.committed:
            self.rollback()

        assert self._atomic is not None
        self._atomic.__exit__(exc_type, exc, tb)
        self._atomic = None

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        transaction.set_rollback(True)
