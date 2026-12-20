from collections.abc import Callable

from event_booking.domain.event import Event

EventFactory = Callable[..., Event]
