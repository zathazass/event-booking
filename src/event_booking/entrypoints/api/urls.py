"""API routes. Each view: parse input, call one service method, format output."""

from django.urls import URLPattern, path

from event_booking.entrypoints.api.views import EventCreateListView, EventSeatsView

urlpatterns: list[URLPattern] = [
    path("events", EventCreateListView.as_view()),
    path("events/<uuid:event_id>/seats", EventSeatsView.as_view()),
]
