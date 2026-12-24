"""Composition root for the API: the one place that picks real adapters.

Views call these factories instead of building services inline, so tests can
monkeypatch them (for example to use a FakeClock).
"""

from event_booking.adapters.unit_of_work import DjangoUnitOfWork
from event_booking.domain.clock import SystemClock
from event_booking.service_layer.services import EventService


def get_event_service() -> EventService:
    clock = SystemClock()
    return EventService(DjangoUnitOfWork(clock), clock)
