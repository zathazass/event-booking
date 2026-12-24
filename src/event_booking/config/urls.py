"""Root URLconf: the HTTP entry point only mounts the API's routes."""

from django.urls import include, path

urlpatterns = [
    path("", include("event_booking.entrypoints.api.urls")),
]
