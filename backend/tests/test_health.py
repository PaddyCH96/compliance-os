def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["version"] == "3.0.0"
    assert "status" in data
    assert "uptime_seconds" in data


def test_liveness(client):
    resp = client.get("/health/live")
    assert resp.status_code == 200
    assert resp.json()["status"] == "alive"


def test_readiness(client):
    resp = client.get("/health/ready")
    assert resp.status_code in (200, 503)
    assert resp.json()["status"] in ("ready", "not ready")


def test_root(client):
    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["version"] == "3.0.0"
    assert "docs" in data
