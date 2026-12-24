from uuid import uuid4

from rest_framework.test import APIClient


def test_t12_5_unknown_event(api_client: APIClient) -> None:
    uid = uuid4()

    response = api_client.get(f"/events/{uid}/seats")

    assert response.status_code == 404
    assert response["Content-Type"] == "application/json"
    assert str(uid) in response.json()["detail"]
