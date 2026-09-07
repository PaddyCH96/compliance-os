def test_list_documents(client, auth_headers):
    resp = client.get("/documents/", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_documents_no_auth(client):
    resp = client.get("/documents/")
    assert resp.status_code == 401
