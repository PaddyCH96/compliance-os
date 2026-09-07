from services.anomaly_service import check_anomalies, calculate_compliance_score
import models


def test_anomaly_rules_missing_gstin():
    tx = models.Transaction(gstin=None, total_amount=1000, gst_amount=180,
                             transaction_type=models.TransactionType.SALE)
    anoms = check_anomalies(tx)
    assert any(a["rule_id"] == "RULE_MISSING_GSTIN" for a in anoms)


def test_anomaly_rules_gst_mismatch():
    tx = models.Transaction(gstin="27ABCDE", total_amount=1000, gst_amount=500,
                             transaction_type=models.TransactionType.SALE)
    anoms = check_anomalies(tx)
    assert any(a["rule_id"] == "RULE_GST_MISMATCH" for a in anoms)


def test_anomaly_rules_revenue_spike():
    tx = models.Transaction(gstin="27ABCDE", total_amount=600000, gst_amount=108000,
                             transaction_type=models.TransactionType.SALE)
    anoms = check_anomalies(tx)
    assert any(a["rule_id"] == "RULE_REVENUE_SPIKE" for a in anoms)


def test_compliance_score_calculation():
    score = calculate_compliance_score([{"rule_id": "RULE_MISSING_GSTIN"}])
    assert score == 75


def test_compliance_score_no_anomalies():
    score = calculate_compliance_score([])
    assert score == 100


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


def test_anomalies_no_auth(client):
    resp = client.get("/anomalies/")
    assert resp.status_code == 401
