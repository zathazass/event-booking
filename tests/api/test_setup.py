from rest_framework.test import APIClient


def test_unknown_url_returns_404(api_client: APIClient) -> None:
    # Proves the URLconf loads and the test client reaches Django; no routes yet.
    response = api_client.get("/no-such-page")

    assert response.status_code == 404
