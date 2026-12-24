"""Input parsing for the API: JSON strings in, typed Python values out.

Serializers only check shape and types (is it a date? a decimal?). Business rules
(sales window order, every seat in one category, ...) stay in the domain.
"""

from typing import Any

from rest_framework import serializers

from event_booking.service_layer.services import CategoryInput, CreateEvent

# Sizes match the ORM columns, so a too-long value is a 400 here, not a DB error.
NAME_MAX = 128
VENUE_MAX = 256
CATEGORY_NAME_MAX = 32
SEAT_LABEL_MAX = 5


class CategorySerializer(serializers.Serializer[dict[str, Any]]):
    name = serializers.CharField(max_length=CATEGORY_NAME_MAX)
    price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    currency = serializers.CharField(min_length=3, max_length=3)
    seats = serializers.ListField(
        child=serializers.CharField(max_length=SEAT_LABEL_MAX), allow_empty=False
    )


class CreateEventSerializer(serializers.Serializer[dict[str, Any]]):
    name = serializers.CharField(max_length=NAME_MAX)
    venue = serializers.CharField(max_length=VENUE_MAX)
    starts_at = serializers.DateTimeField()
    sales_start = serializers.DateTimeField()
    sales_end = serializers.DateTimeField()
    seats = serializers.ListField(
        child=serializers.CharField(max_length=SEAT_LABEL_MAX), allow_empty=False
    )
    categories = CategorySerializer(many=True, allow_empty=False)

    def to_command(self) -> CreateEvent:
        data = self.validated_data
        return CreateEvent(
            name=data["name"],
            venue=data["venue"],
            starts_at=data["starts_at"],
            sales_start=data["sales_start"],
            sales_end=data["sales_end"],
            seat_labels=tuple(data["seats"]),
            categories=tuple(
                CategoryInput(
                    name=c["name"],
                    price=c["price"],
                    currency=c["currency"],
                    seat_labels=tuple(c["seats"]),
                )
                for c in data["categories"]
            ),
        )
