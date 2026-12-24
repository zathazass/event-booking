"""Turn domain errors into HTTP responses, in one place for every view.

Views never catch domain errors themselves (T12.7): they let them rise, and DRF
calls this handler. Unknown errors return None, so they stay loud (500).
"""

from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from event_booking.domain.errors import EventNotFoundError

STATUS_FOR: dict[type[Exception], int] = {
    EventNotFoundError: status.HTTP_404_NOT_FOUND,
}


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    response = drf_exception_handler(exc, context)
    if response is not None:
        return response  # DRF's own errors (bad JSON, 405, ...)
    for error_type, code in STATUS_FOR.items():
        if isinstance(exc, error_type):
            return Response({"detail": str(exc)}, status=code)
    return None
