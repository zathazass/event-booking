from typing import Protocol
from uuid import UUID

from django.db import transaction
from django.db.models import Prefetch, QuerySet

from event_booking.adapters.orm.models import CategoryModel, EventModel, SeatModel
from event_booking.domain.clock import Clock
from event_booking.domain.errors import EventNotFoundError
from event_booking.domain.event import Category, Event, Seat, SeatStatus
from event_booking.domain.money import Money


class EventRepository(Protocol):
    def add(self, event: Event) -> None: ...

    def get(self, event_id: UUID) -> Event:
        """Raises EventNotFoundError if no event has this id."""

    def list(self) -> list[Event]: ...


class InMemoryEventRepository:
    def __init__(self) -> None:
        self._events: dict[UUID, Event] = {}

    def add(self, event: Event) -> None:
        self._events[event.id] = event

    def get(self, event_id: UUID) -> Event:
        if event_id not in self._events:
            raise EventNotFoundError(f"event {event_id} not found")
        return self._events[event_id]

    def list(self) -> list[Event]:
        return sorted(self._events.values(), key=lambda x: x.starts_at)


class DjangoEventRepository:
    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    def add(self, event: Event) -> None:
        with transaction.atomic():
            event_model, _ = EventModel.objects.update_or_create(
                defaults={
                    "name": event.name,
                    "venue": event.venue,
                    "starts_at": event.starts_at,
                    "sales_start": event.sales_start,
                    "sales_end": event.sales_end,
                },
                id=event.id,
            )

            for c in event.categories:
                CategoryModel.objects.update_or_create(
                    event=event_model,
                    name=c.name,
                    defaults={
                        "price_amount": c.price.value,
                        "currency": c.price.currency,
                    },
                )

            for seat in event.seats.values():
                if (
                    seat.category is None
                ):  # impossible inside an Event; narrows the type
                    raise ValueError(f"seat {seat.label} has no category")
                SeatModel.objects.update_or_create(
                    event=event_model,
                    label=seat.label,
                    defaults={
                        "category": self._get_category(event_model, seat.category.name),
                        "status": seat.status.value,
                        "owner": seat.owner,
                        "expires_at": seat.expires_at,
                    },
                )

    def _get_category(self, event: EventModel, name: str) -> CategoryModel:
        return CategoryModel.objects.get(event=event, name=name)

    def get(self, event_id: UUID) -> Event:
        try:
            event_model = EventModel.objects.prefetch_related(
                "categories",
                # SQL has no row order without ORDER BY; id = the order add() saved
                Prefetch("seats", queryset=SeatModel.objects.order_by("id")),
            ).get(id=event_id)
        except EventModel.DoesNotExist as err:
            raise EventNotFoundError(f"event {event_id} not found") from err

        seat_models: list[SeatModel] = list(event_model.seats.all())
        seats = [
            Seat.restore(s.label, SeatStatus(s.status), s.owner, s.expires_at)
            for s in seat_models
        ]

        category_models: QuerySet[CategoryModel] = event_model.categories.all()

        categories = [
            Category(
                c.name,
                Money(c.price_amount, c.currency),
                frozenset(s.label for s in seat_models if s.category_id == c.id),
            )
            for c in category_models
        ]

        return Event(
            id=event_model.id,
            name=event_model.name,
            starts_at=event_model.starts_at,
            venue=event_model.venue,
            sales_start=event_model.sales_start,
            sales_end=event_model.sales_end,
            clock=self._clock,
            seats=seats,
            categories=categories,
            discount_codes=[],  # TODO: later
        )

    def list(self) -> list[Event]:
        return [
            self.get(event.id) for event in EventModel.objects.order_by("starts_at")
        ]
