"""The database enforces business rules itself, even when the domain is bypassed.

Rows under test are inserted with raw SQL, so neither the domain nor the ORM
can stop them: only a database constraint can.
"""

from decimal import Decimal
from uuid import UUID

import pytest
from django.db import IntegrityError, connection

from event_booking.adapters.orm.models import CategoryModel, EventModel
from tests.support.data import (
    EVENT_ID,
    EVENT_NAME,
    EVENT_SALES_END,
    EVENT_SALES_START,
    EVENT_STARTS_AT,
    EVENT_VENUE,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def event_row() -> EventModel:
    return EventModel.objects.create(
        id=EVENT_ID,
        name=EVENT_NAME,
        venue=EVENT_VENUE,
        starts_at=EVENT_STARTS_AT,
        sales_start=EVENT_SALES_START,
        sales_end=EVENT_SALES_END,
    )


@pytest.fixture
def category_row(event_row: EventModel) -> CategoryModel:
    return CategoryModel.objects.create(
        event=event_row, name="REGULAR", price_amount=Decimal("1000.00"), currency="INR"
    )


def _insert_seat(event_id: UUID, category_id: int, label: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO orm_seatmodel (event_id, category_id, label, status)"
            " VALUES (%s, %s, %s, 'free')",
            [event_id, category_id, label],
        )


def _insert_category(event_id: UUID, name: str, price: Decimal) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO orm_categorymodel (event_id, name, price_amount, currency)"
            " VALUES (%s, %s, %s, 'INR')",
            [event_id, name, price],
        )


def test_t10_3_db_rejects_duplicate_seat(category_row: CategoryModel) -> None:
    _insert_seat(EVENT_ID, category_row.id, "A3")

    with pytest.raises(IntegrityError, match="unique_seat_label_per_event"):
        _insert_seat(EVENT_ID, category_row.id, "A3")


def test_db_rejects_duplicate_category_name(category_row: CategoryModel) -> None:
    with pytest.raises(IntegrityError, match="unique_category_name_per_event"):
        _insert_category(EVENT_ID, "REGULAR", Decimal("500.00"))


def test_t10_4_db_rejects_negative_price(event_row: EventModel) -> None:
    with pytest.raises(IntegrityError, match="category_price_not_negative"):
        _insert_category(EVENT_ID, "CHEAP", Decimal("-1.00"))


def test_db_accepts_zero_price(event_row: EventModel) -> None:
    _insert_category(EVENT_ID, "FREE_ENTRY", Decimal("0.00"))

    assert CategoryModel.objects.get(name="FREE_ENTRY").price_amount == Decimal("0.00")


def _set_event_status(event_id: UUID, status: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE orm_eventmodel SET status = %s WHERE id = %s",
            [status, event_id],
        )


def test_db_rejects_unknown_event_status(event_row: EventModel) -> None:
    with pytest.raises(IntegrityError, match="event_status_valid"):
        _set_event_status(event_row.id, "bogus")
