def test_tenant_isolation(client):
    resp = client.post("/auth/register", json={
        "email": "orgc@test.com",
        "password": "pass123",
        "full_name": "Org C User",
        "org_name": "Org C",
    })
    assert resp.status_code == 200
    other_token = resp.json()["access_token"]
    other_headers = {"Authorization": f"Bearer {other_token}"}

    resp = client.get("/transactions/", headers=other_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 0

    resp = client.get("/documents/", headers=other_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 0

    resp = client.get("/anomalies/", headers=other_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 0
