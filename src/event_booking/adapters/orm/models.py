"""Django ORM models: the database shape of the domain.

These are NOT domain objects. The Postgres repository maps them to and from
event_booking.domain.event.Event (Day 9). Keep business rules out of this file.
"""

from django.db import models

from event_booking.domain.event import EventStatus
from event_booking.domain.seat import SeatStatus


class EventModel(models.Model):
    id = models.UUIDField(primary_key=True)
    name = models.CharField(max_length=128)
    venue = models.CharField(max_length=256)
    starts_at = models.DateTimeField()
    sales_start = models.DateTimeField()
    sales_end = models.DateTimeField()
    status = models.CharField(
        max_length=16,
        choices=[(s.value, s.name) for s in EventStatus],
        default=EventStatus.DRAFT.value,
    )

    class Meta:
        constraints = (
            models.CheckConstraint(
                condition=models.Q(status__in=[s.value for s in EventStatus]),
                name="event_status_valid",
            ),
        )


class CategoryModel(models.Model):
    event = models.ForeignKey(
        EventModel, on_delete=models.CASCADE, related_name="categories"
    )
    name = models.CharField(max_length=32)
    price_amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3)

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=["event", "name"], name="unique_category_name_per_event"
            ),
            models.CheckConstraint(  # BR-13
                condition=models.Q(price_amount__gte=0),
                name="category_price_not_negative",
            ),
        )


class SeatModel(models.Model):
    event = models.ForeignKey(
        EventModel, on_delete=models.CASCADE, related_name="seats"
    )
    category = models.ForeignKey(CategoryModel, on_delete=models.PROTECT)
    label = models.CharField(max_length=5)
    status = models.CharField(
        max_length=16,
        choices=[(s.value, s.name) for s in SeatStatus],
        default=SeatStatus.FREE.value,
    )
    owner = models.EmailField(max_length=254, null=True)
    expires_at = models.DateTimeField(null=True)

    class Meta:
        constraints = (
            models.UniqueConstraint(  # BR-1
                fields=["event", "label"], name="unique_seat_label_per_event"
            ),
        )
