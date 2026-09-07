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


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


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
    resp = TestClient(app).post("/auth/register", json={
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


@pytest.fixture(scope="session")
def org_b_token():
    resp = TestClient(app).post("/auth/register", json={
        "email": "orgb@test.com",
        "password": "testpass123",
        "full_name": "Org B User",
        "org_name": "Org B",
    })
    assert resp.status_code == 200, f"Register failed: {resp.text}"
    return resp.json()["access_token"]


@pytest.fixture(scope="session")
def org_b_headers(org_b_token):
    return {"Authorization": f"Bearer {org_b_token}"}
