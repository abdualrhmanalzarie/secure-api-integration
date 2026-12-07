
import httpx
import pytest

from fastapi.testclient import TestClient

from gateway.main import app
from gateway import security, soap_client
from legacy_service.main import app as legacy_app

ENDPOINT = "/api/v1/citizens/lookup"

HEADERS = {"X-API-Key": "test-partner-1"}

PAYLOAD = {"record_id": "record-101"}

REAL_ASYNC_CLIENT = httpx.AsyncClient


def set_transport(monkeypatch, transport):
    monkeypatch.setattr(
        soap_client.httpx,
        "AsyncClient",
        lambda **kwargs: REAL_ASYNC_CLIENT(
            transport=transport, **kwargs
        )
    )


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(
        security,
        "PARTNER_KEYS",
        {
            f"partner-{i}": f"test-partner-{i}"
            for i in range(1, 6)
        }
    )

    security.request_history.clear()

    set_transport(
        monkeypatch,
        httpx.ASGITransport(app=legacy_app)
    )

    with TestClient(app) as test_client:
        yield test_client

    security.request_history.clear()


# Test 1: Health check
def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


# Test 2: Successful integration
def test_successful_integration(client):
    response = client.post(
        ENDPOINT, json=PAYLOAD, headers=HEADERS
    )
    assert response.status_code == 200
    assert response.json() == {
        "record_id": "record-101",
        "status": "Active"
    }


# Test 3: Missing API key
def test_missing_api_key(client):
    response = client.post(ENDPOINT, json=PAYLOAD)
    assert response.status_code == 401


# Test 4: Invalid API key
def test_invalid_api_key(client):
    response = client.post(
        ENDPOINT,
        json=PAYLOAD,
        headers={"X-API-Key": "invalid-key"}
    )
    assert response.status_code == 401


# Test 5: Record not found
def test_record_not_found(client):
    response = client.post(
        ENDPOINT,
        json={"record_id": "record-999"},
        headers=HEADERS
    )
    assert response.status_code == 404


# Test 6: Invalid input
def test_invalid_input(client):
    response = client.post(
        ENDPOINT,
        json={"record_id": "invalid"},
        headers=HEADERS
    )
    assert response.status_code == 422


# Test 7: Rate limiting
def test_rate_limiting(client):
    for _ in range(5):
        response = client.post(
            ENDPOINT, json=PAYLOAD, headers=HEADERS
        )
        assert response.status_code == 200

    response = client.post(
        ENDPOINT, json=PAYLOAD, headers=HEADERS
    )
    assert response.status_code == 429
    assert "Retry-After" in response.headers


# Test 8: Backend unavailable
def test_backend_unavailable(client, monkeypatch):

    def handler(request):
        raise httpx.ConnectError(
            "Simulated backend failure",
            request=request
        )

    set_transport(
        monkeypatch, httpx.MockTransport(handler)
    )

    response = client.post(
        ENDPOINT, json=PAYLOAD, headers=HEADERS
    )
    assert response.status_code == 502


# Test 9: Backend timeout
def test_backend_timeout(client, monkeypatch):

    def handler(request):
        raise httpx.ReadTimeout(
            "Simulated timeout",
            request=request
        )

    set_transport(
        monkeypatch, httpx.MockTransport(handler)
    )

    response = client.post(
        ENDPOINT, json=PAYLOAD, headers=HEADERS
    )
    assert response.status_code == 504


# Test 10: Request tracking
def test_request_id(client):
    response = client.get("/health")
    assert "X-Request-ID" in response.headers


# Test 11: Invalid SOAP response
def test_invalid_soap_response(client, monkeypatch):

    def handler(request):
        return httpx.Response(
            200, content=b"<invalid-xml"
        )

    set_transport(
        monkeypatch, httpx.MockTransport(handler)
    )

    response = client.post(
        ENDPOINT, json=PAYLOAD, headers=HEADERS
    )
    assert response.status_code == 502
