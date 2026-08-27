def test_register_success(client):
    resp = client.post("/auth/register", json={
        "email": "newuser@test.com",
        "password": "testpass123",
        "full_name": "New User",
        "org_name": "New Org",
        "org_gstin": "27AAAAA0000A1Z5",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_register_duplicate(client):
    resp = client.post("/auth/register", json={
        "email": "dup@test.com",
        "password": "testpass123",
        "full_name": "Dup User",
        "org_name": "Dup Org",
    })
    assert resp.status_code == 200
    resp2 = client.post("/auth/register", json={
        "email": "dup@test.com",
        "password": "testpass123",
        "full_name": "Dup User 2",
        "org_name": "Dup Org 2",
    })
    assert resp2.status_code == 400


def test_login_success(client):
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


def test_login_nonexistent_user(client):
    resp = client.post("/auth/login", json={
        "email": "nobody@test.com",
        "password": "testpass123",
    })
    assert resp.status_code == 401


def test_me(client, auth_headers):
    resp = client.get("/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "admin@test.com"
    assert data["role"] == "admin"


def test_me_no_auth(client):
    resp = client.get("/auth/me")
    assert resp.status_code == 401


def test_change_password(client, auth_headers):
    resp = client.post("/auth/change-password", json={
        "current_password": "testpass123",
        "new_password": "newpass456",
    }, headers=auth_headers)
    assert resp.status_code == 200
    login_resp = client.post("/auth/login", json={
        "email": "admin@test.com",
        "password": "newpass456",
    })
    assert login_resp.status_code == 200
    client.post("/auth/change-password", json={
        "current_password": "newpass456",
        "new_password": "testpass123",
    }, headers=auth_headers)
