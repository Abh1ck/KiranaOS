from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_json_and_database_ok():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"ok", "degraded"}
    assert body["app"] == "KiranaOS"
    assert "database" in body
    assert body["database"]["ok"] is True
    assert body["mcp"]["note"]


def test_health_available_under_api_v1():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["database"]["ok"] is True


def test_docs_and_openapi_available():
    docs = client.get("/docs")
    openapi = client.get("/openapi.json")
    assert docs.status_code == 200
    assert openapi.status_code == 200
    assert openapi.json()["info"]["title"] == "KiranaOS API"


def test_unknown_route_uses_consistent_error_shape():
    response = client.get("/definitely-missing")
    assert response.status_code == 404
    body = response.json()
    assert body["detail"]
    assert body["code"] == "not_found"
