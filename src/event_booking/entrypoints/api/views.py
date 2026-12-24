from dataclasses import asdict
from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from event_booking.entrypoints.api.dependencies import get_event_service


class EventSeatsView(APIView):
    def get(self, request: Request, event_id: UUID) -> Response:
        seats = get_event_service().seat_map(event_id)
        return Response([asdict(seat) for seat in seats])
