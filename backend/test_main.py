import pytest
from tests.conftest import *  # noqa: F401,F403 — backward compat shim


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["version"] == "3.0.0"


def test_liveness(client):
    resp = client.get("/health/live")
    assert resp.status_code == 200


def test_register_duplicate(client):
    resp = client.post("/auth/register", json={
        "email": "other@dup.com",
        "password": "testpass123",
        "full_name": "Dup",
        "org_name": "Dup Org",
    })
    assert resp.status_code == 200


def test_login(client, auth_headers):
    resp = client.post("/auth/login", json={
        "email": "admin@test.com",
        "password": "testpass123",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password(client):
    resp = client.post("/auth/login", json={
        "email": "admin@test.com",
        "password": "wrongpass",
    })
    assert resp.status_code == 401


def test_me(client, auth_headers):
    resp = client.get("/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "admin@test.com"
    assert resp.json()["role"] == "admin"


def test_me_no_auth(client):
    resp = client.get("/auth/me")
    assert resp.status_code == 401


def test_anomaly_rules():
    from services.anomaly_service import check_anomalies, calculate_compliance_score
    import models

    tx = models.Transaction(gstin=None, total_amount=1000, gst_amount=180,
                             transaction_type=models.TransactionType.SALE)
    anoms = check_anomalies(tx)
    assert any(a["rule_id"] == "RULE_MISSING_GSTIN" for a in anoms)

    tx2 = models.Transaction(gstin="27ABCDE", total_amount=1000, gst_amount=500,
                              transaction_type=models.TransactionType.SALE)
    anoms2 = check_anomalies(tx2)
    assert any(a["rule_id"] == "RULE_GST_MISMATCH" for a in anoms2)

    tx3 = models.Transaction(gstin="27ABCDE", total_amount=600000, gst_amount=108000,
                              transaction_type=models.TransactionType.SALE)
    anoms3 = check_anomalies(tx3)
    assert any(a["rule_id"] == "RULE_REVENUE_SPIKE" for a in anoms3)

    score = calculate_compliance_score([{"rule_id": "RULE_MISSING_GSTIN"}])
    assert score == 75


def test_upload_no_auth(client):
    resp = client.post("/upload/", files={"file": ("test.txt", b"test data")})
    assert resp.status_code == 401


def test_upload_invoice(client, auth_headers):
    content = b"""
    TAX INVOICE - Test Vendor
    GSTIN: 27ABCDE1234F1Z5 | Date: 2024-01-15 | No: INV-001
    Total: 1180.00 | GST: 180.00
    """
    resp = client.post("/upload/", files={"file": ("invoice.txt", content)},
                       headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "DONE"
    assert len(data["transactions"]) == 1


def test_list_documents(client, auth_headers):
    resp = client.get("/documents/", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_list_transactions(client, auth_headers):
    resp = client.get("/transactions/", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_summary(client, auth_headers):
    resp = client.get("/transactions/summary?month=2024-01", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_sales" in data
    assert "compliance_score" in data


def test_export(client, auth_headers):
    resp = client.get("/transactions/export?month=2024-01&format=json", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.headers["content-disposition"].startswith("attachment")


def test_list_anomalies(client, auth_headers):
    resp = client.get("/anomalies/", headers=auth_headers)
    assert resp.status_code == 200


def test_resolve_anomaly(client, auth_headers):
    resp = client.get("/anomalies/", headers=auth_headers)
    anoms = resp.json()
    if anoms:
        anom_id = anoms[0]["id"]
        resp2 = client.patch(f"/anomalies/{anom_id}/resolve", headers=auth_headers)
        assert resp2.status_code == 200


def test_tenant_isolation(client):
    resp = client.post("/auth/register", json={
        "email": "other@org2.com",
        "password": "pass123",
        "full_name": "Other User",
        "org_name": "Other Org",
    })
    assert resp.status_code == 200
    other_token = resp.json()["access_token"]
    other_headers = {"Authorization": f"Bearer {other_token}"}

    resp = client.get("/transactions/", headers=other_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 0
