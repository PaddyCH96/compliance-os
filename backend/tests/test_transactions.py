def test_list_transactions(client, auth_headers):
    resp = client.get("/transactions/", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_transactions_with_month(client, auth_headers):
    resp = client.get("/transactions/?month=2024-01", headers=auth_headers)
    assert resp.status_code == 200


def test_summary(client, auth_headers):
    resp = client.get("/transactions/summary?month=2024-01", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_sales" in data
    assert "compliance_score" in data


def test_export_json(client, auth_headers):
    resp = client.get("/transactions/export?month=2024-01&format=json", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.headers["content-disposition"].startswith("attachment")


def test_export_csv(client, auth_headers):
    resp = client.get("/transactions/export?month=2024-01&format=csv", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.headers["content-disposition"].startswith("attachment")


def test_export_invalid_format(client, auth_headers):
    resp = client.get("/transactions/export?month=2024-01&format=xml", headers=auth_headers)
    assert resp.status_code == 400


def test_no_auth(client):
    resp = client.get("/transactions/")
    assert resp.status_code == 401
