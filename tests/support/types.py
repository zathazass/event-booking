from collections.abc import Callable

from event_booking.event import Event

EventFactory = Callable[..., Event]
