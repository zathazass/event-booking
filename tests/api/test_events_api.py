from uuid import uuid4

import pytest
from rest_framework.test import APIClient

from event_booking.domain.event import Event
from tests.support.data import EVENT_ID, EVENT_NAME, EVENT_VENUE


def test_t12_5_unknown_event(api_client: APIClient) -> None:
    uid = uuid4()

    response = api_client.get(f"/events/{uid}/seats")

    assert response.status_code == 404
    assert response["Content-Type"] == "application/json"
    assert str(uid) in response.json()["detail"]


def test_t12_6_create_draft_event(api_client: APIClient) -> None:
    data = {
        "name": "Jazz Night",
        "venue": "Riverside Hall, Chennai",
        "starts_at": "2026-12-31T20:00:00+05:30",
        "sales_start": "2026-12-01T10:00:00+05:30",
        "sales_end": "2026-12-31T20:00:00+05:30",
        "seats": ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10"],
        "categories": [
            {
                "name": "VIP",
                "price": "2000.00",
                "currency": "INR",
                "seats": ["A1", "A2"],
            },
            {
                "name": "REGULAR",
                "price": "1000.00",
                "currency": "INR",
                "seats": ["A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10"],
            },
        ],
    }
    response = api_client.post("/events", data, format="json")

    assert response.status_code == 201

    event_id = response.json()["id"]
    listed = api_client.get("/events").json()
    assert event_id not in [e["id"] for e in listed]

    seats = api_client.get(f"/events/{event_id}/seats").json()
    assert len(seats) == 10


@pytest.mark.usefixtures("api_draft_event")
def test_t12_1_list_events(api_client: APIClient, api_event: Event) -> None:
    response = api_client.get("/events")

    assert response.status_code == 200
    # One equality: draft hidden, one row, right values, no leaked fields.
    assert response.json() == [
        {
            "id": str(EVENT_ID),
            "name": EVENT_NAME,
            "venue": EVENT_VENUE,
            # Postgres keeps the instant, not the zone: 20:00 IST comes back as UTC.
            "starts_at": "2026-12-31T14:30:00Z",
        }
    ]
