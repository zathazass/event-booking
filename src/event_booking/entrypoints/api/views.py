from dataclasses import asdict
from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from event_booking.entrypoints.api.dependencies import get_event_service
from event_booking.entrypoints.api.serializers import CreateEventSerializer


class EventSeatsView(APIView):
    def get(self, request: Request, event_id: UUID) -> Response:
        seats = get_event_service().seat_map(event_id)
        return Response([asdict(seat) for seat in seats])


class EventCreateListView(APIView):
    def get(self, request: Request) -> Response:
        events = get_event_service().list_published()
        return Response([asdict(event) for event in events])

    def post(self, request: Request) -> Response:
        serializer = CreateEventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = get_event_service().create(serializer.to_command())
        return Response(asdict(event), status=201)
