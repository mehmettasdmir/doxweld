from fastapi.testclient import TestClient
from backend.main import app


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "external_tools" in data
    assert "libreoffice" in data["external_tools"]
    assert "ghostscript" in data["external_tools"]
    assert isinstance(data["warnings"], list)
