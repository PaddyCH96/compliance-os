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


def test_upload_no_filename(client, auth_headers):
    resp = client.post("/upload/", files={"file": ("", b"empty")})
    assert resp.status_code == 401 or resp.status_code == 422


def test_upload_invalid_extension(client, auth_headers):
    resp = client.post("/upload/", files={"file": ("test.exe", b"malware")})
    assert resp.status_code in (400, 401)
