"""Django ORM models: the database shape of the domain.

These are NOT domain objects. The Postgres repository maps them to and from
event_booking.domain.event.Event (Day 9). Keep business rules out of this file.
"""

from django.db import models

from event_booking.domain.event import SeatStatus


class EventModel(models.Model):
    id = models.UUIDField(primary_key=True)
    name = models.CharField(max_length=128)
    venue = models.CharField(max_length=256)
    starts_at = models.DateTimeField()
    sales_start = models.DateTimeField()
    sales_end = models.DateTimeField()


class CategoryModel(models.Model):
    event = models.ForeignKey(
        EventModel, on_delete=models.CASCADE, related_name="categories"
    )
    name = models.CharField(max_length=32)
    price_amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3)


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
