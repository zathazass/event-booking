from decimal import Decimal

from event_booking.adapters.repository import EventRepository
from event_booking.domain.event import Event
from event_booking.domain.money import Money


def test_t9_2_decimal_roundtrip(event: Event, repo: EventRepository) -> None:
    event.set_category_price("VIP", Money(Decimal("1234.56"), "INR"))

    repo.add(event)

    loaded = repo.get(event.id)
    price = loaded.get_category_price("VIP")

    assert price == Money(Decimal("1234.56"), "INR")
    assert isinstance(price.value, Decimal)
