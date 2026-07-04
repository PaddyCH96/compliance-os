import pytest
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from main import app
from database import Base, get_db
import models

TEST_DB_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///./test.db")
_is_sqlite = TEST_DB_URL.startswith("sqlite")
test_engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    try:
        db = TestSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    if os.path.exists("./test.db"):
        os.remove("./test.db")


@pytest.fixture(scope="function")
def db_session():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session")
def auth_token():
    resp = client.post("/auth/register", json={
        "email": "admin@test.com",
        "password": "testpass123",
        "full_name": "Test Admin",
        "org_name": "Test Org",
        "org_gstin": "27AAAAA0000A1Z5",
    })
    assert resp.status_code == 200, f"Register failed: {resp.text}"
    return resp.json()["access_token"]


@pytest.fixture(scope="session")
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


# --- Health ---
def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["version"] == "2.0.0"


def test_liveness():
    resp = client.get("/health/live")
    assert resp.status_code == 200


# --- Auth ---
def test_register_duplicate(auth_headers):
    resp = client.post("/auth/register", json={
        "email": "other@dup.com",
        "password": "testpass123",
        "full_name": "Dup",
        "org_name": "Dup Org",
    })
    assert resp.status_code == 200


def test_login(auth_headers):
    resp = client.post("/auth/login", json={
        "email": "admin@test.com",
        "password": "testpass123",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password():
    resp = client.post("/auth/login", json={
        "email": "admin@test.com",
        "password": "wrongpass",
    })
    assert resp.status_code == 401


def test_me(auth_headers):
    resp = client.get("/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "admin@test.com"
    assert resp.json()["role"] == "admin"


def test_me_no_auth():
    resp = client.get("/auth/me")
    assert resp.status_code == 401


# --- Anomalies ---
def test_anomaly_rules():
    from services.anomaly_service import check_anomalies, calculate_compliance_score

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


# --- Upload ---
def test_upload_no_auth():
    resp = client.post("/upload/", files={"file": ("test.txt", b"test data")})
    assert resp.status_code == 401


def test_upload_invoice(auth_headers):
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


# --- Documents ---
def test_list_documents(auth_headers):
    resp = client.get("/documents/", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


# --- Transactions ---
def test_list_transactions(auth_headers):
    resp = client.get("/transactions/", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_summary(auth_headers):
    resp = client.get("/transactions/summary?month=2024-01", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_sales" in data
    assert "compliance_score" in data


def test_export(auth_headers):
    resp = client.get("/transactions/export?month=2024-01&format=json", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.headers["content-disposition"].startswith("attachment")


# --- Anomalies API ---
def test_list_anomalies(auth_headers):
    resp = client.get("/anomalies/", headers=auth_headers)
    assert resp.status_code == 200


# --- Anomaly resolve ---
def test_resolve_anomaly(auth_headers):
    resp = client.get("/anomalies/", headers=auth_headers)
    anoms = resp.json()
    if anoms:
        anom_id = anoms[0]["id"]
        resp2 = client.patch(f"/anomalies/{anom_id}/resolve", headers=auth_headers)
        assert resp2.status_code == 200


# --- Tenant isolation ---
def test_tenant_isolation():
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
