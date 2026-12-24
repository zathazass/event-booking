from datetime import timedelta
from decimal import Decimal

from event_booking.adapters.repository import EventRepository
from event_booking.domain.event import Event
from event_booking.domain.money import Money
from tests.support.data import EVENT_STARTS_AT


def test_t9_2_decimal_roundtrip(event: Event, postgres_repo: EventRepository) -> None:
    repo = postgres_repo
    event.set_category_price("VIP", Money(Decimal("1234.56"), "INR"))

    repo.add(event)

    loaded = repo.get(event.id)
    price = loaded.get_category_price("VIP")

    assert price == Money(Decimal("1234.56"), "INR")
    assert isinstance(price.value, Decimal)


def test_t9_3_datetime_roundtrip(event: Event, postgres_repo: EventRepository) -> None:
    repo = postgres_repo
    repo.add(event)

    loaded = repo.get(event.id)

    assert loaded.starts_at.tzinfo is not None
    assert loaded.starts_at == EVENT_STARTS_AT
    assert loaded.starts_at.utcoffset() == timedelta(0)
