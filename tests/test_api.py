
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_home_page():
    response = client.get("/")
    assert response.status_code == 200


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200


def test_openapi_documentation():
    response = client.get("/openapi.json")
    assert response.status_code == 200

    data = response.json()
    assert "paths" in data


def test_orders_endpoint_requires_authentication():
    response = client.get("/api/orders/1")
    assert response.status_code in [401, 403]


def test_rider_offers_endpoint_requires_authentication():
    response = client.get("/api/riders/1/offers")
    assert response.status_code in [401, 403]
