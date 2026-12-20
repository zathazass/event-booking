from event_booking.domain.event import Event

SnapShot = list[tuple[str, bool, str | None]]


def snapshot_event(event: Event) -> SnapShot:
    return [(seat.label, seat.is_free, seat.owner) for seat in event.seats.values()]
