"""API routes. Each view: parse input, call one service method, format output."""

from django.urls import URLPattern, path

from event_booking.entrypoints.api.views import EventSeatsView

urlpatterns: list[URLPattern] = [
    path("events/<uuid:event_id>/seats", EventSeatsView.as_view()),
]
