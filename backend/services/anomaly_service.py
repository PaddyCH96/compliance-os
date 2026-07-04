import logging
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import extract
import models

logger = logging.getLogger(__name__)

RULES = {
    "RULE_MISSING_GSTIN": {
        "severity": "high",
        "deduction": 25,
        "suggestion": "Add vendor GSTIN for ITC eligibility. Request corrected invoice from supplier.",
    },
    "RULE_GST_MISMATCH": {
        "severity": "high",
        "deduction": 20,
        "suggestion": "Verify GST rate applied. Common rates: 5% (essentials), 12% (processed), 18% (standard), 28% (luxury).",
    },
    "RULE_DUPLICATE_INVOICE": {
        "severity": "critical",
        "deduction": 30,
        "suggestion": "Investigate duplicate entry. Verify with original invoice and remove duplicate if confirmed.",
    },
    "RULE_REVENUE_SPIKE": {
        "severity": "medium",
        "deduction": 10,
        "suggestion": "Review large transaction for accuracy. Large spikes may attract GST department scrutiny.",
    },
    "RULE_UNUSUAL_SUPPLIER": {
        "severity": "medium",
        "deduction": 15,
        "suggestion": "Verify new or unusual supplier. Check supplier GSTIN on GST portal before claiming ITC.",
    },
    "RULE_ABNORMAL_SPENDING": {
        "severity": "low",
        "deduction": 5,
        "suggestion": "Review expense category. Spending pattern differs significantly from monthly average.",
    },
    "RULE_FILING_RISK": {
        "severity": "high",
        "deduction": 20,
        "suggestion": "Filing risk detected. Ensure all invoices are reconciled before GSTR-3B filing deadline.",
    },
    "RULE_HSN_MISMATCH": {
        "severity": "low",
        "deduction": 5,
        "suggestion": "Verify HSN/SAC code. Incorrect codes may lead to wrong GST rate application.",
    },
}


def check_anomalies(tx, db: Optional[Session] = None, org_id: Optional[str] = None) -> List[dict]:
    anomalies = []

    if not tx.gstin:
        anomalies.append(_build("RULE_MISSING_GSTIN"))

    if tx.total_amount and tx.gst_amount:
        implied_rate = tx.gst_amount / tx.total_amount
        valid_rates = [0.18, 0.12, 0.05, 0.28, 0.0]
        is_known = False
        for rate in valid_rates:
            expected = rate / (1 + rate)
            if abs(implied_rate - expected) < 0.02:
                is_known = True
                break
        if not is_known and tx.gst_amount > 0:
            anomalies.append(_build("RULE_GST_MISMATCH",
                                     f"Unusual GST calculation (Implied: {implied_rate*100:.1f}%)"))

    if tx.transaction_type == models.TransactionType.SALE and tx.total_amount > 500000:
        anomalies.append(_build("RULE_REVENUE_SPIKE"))

    if db and org_id:
        recent = db.query(models.Transaction).filter(
            models.Transaction.org_id == org_id,
            models.Transaction.vendor_name == tx.vendor_name,
        ).count()
        if recent <= 1 and tx.vendor_name:
            anomalies.append(_build("RULE_UNUSUAL_SUPPLIER",
                                     f"New supplier: {tx.vendor_name}"))

        monthly_avg = _monthly_avg_spend(db, org_id, tx.transaction_type)
        if monthly_avg > 0 and tx.total_amount > monthly_avg * 3:
            anomalies.append(_build("RULE_ABNORMAL_SPENDING"))

    if tx.hsn_sac_code:
        from services.llm_extractor import VALID_HSN_PREFIXES
        if not any(tx.hsn_sac_code.startswith(p) for p in VALID_HSN_PREFIXES):
            anomalies.append(_build("RULE_HSN_MISMATCH"))

    return anomalies


def _build(rule_id: str, description: Optional[str] = None) -> dict:
    rule = RULES.get(rule_id, {"severity": "low", "deduction": 5, "suggestion": ""})
    return {
        "rule_id": rule_id,
        "severity": rule["severity"],
        "description": description or rule_id.replace("RULE_", "").replace("_", " ").title(),
        "remediation_suggestion": rule["suggestion"],
    }


def _monthly_avg_spend(db: Session, org_id: str, tx_type) -> float:
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    txs = db.query(models.Transaction).filter(
        models.Transaction.org_id == org_id,
        models.Transaction.transaction_type == tx_type,
        extract('year', models.Transaction.date) == now.year,
    ).all()
    if not txs:
        return 0.0
    return sum(t.total_amount for t in txs) / max(len(set(t.date.month for t in txs if t.date)), 1)


def calculate_compliance_score(anomaly_list: list) -> int:
    score = 100
    for a in anomaly_list:
        rule_id = a.get("rule_id") if isinstance(a, dict) else a[1]
        deduction = RULES.get(rule_id, {}).get("deduction", 5)
        score -= deduction
    return max(0, score)
