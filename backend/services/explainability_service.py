import logging
from sqlalchemy.orm import Session
import models
from services.risk_scoring_service import compute_risk_score
from services.reconciliation_intelligence_service import generate_reconciliation_report

logger = logging.getLogger(__name__)


def explain_risk_score(db: Session, org_id: str, month: str) -> dict:
    """
    Returns the risk score with a complete explainability chain.
    Every rule has: source transactions, triggered rules, confidence, and recommendations.
    """
    result = compute_risk_score(db, org_id, month)
    if "error" in result:
        return result

    chain = []
    for step in result.get("reasoning_chain", []):
        rule_id = step.get("rule", "UNKNOWN")
        transactions = _get_transactions_for_rule(db, org_id, month, rule_id)
        anomalies = _get_anomalies_for_rule(db, org_id, month, rule_id)

        chain.append({
            "step": step.get("step"),
            "rule": rule_id,
            "description": step.get("description", ""),
            "severity": step.get("severity", "medium"),
            "impact": step.get("impact", 0),
            "confidence": _confidence_for_rule(rule_id, step),
            "source_transactions": [{"id": t.id, "vendor": t.vendor_name, "amount": t.total_amount}
                                     for t in transactions[:5]],
            "source_anomalies": [{"id": a.id, "description": a.description, "severity": a.severity.value}
                                  for a in anomalies[:5]],
            "recommendation": step.get("recommendation", ""),
        })

    return {
        "score": result.get("overall_score"),
        "label": result.get("label"),
        "reasoning_chain": chain,
        "improvement_actions": result.get("improvement_actions", []),
        "explainability_score": _compute_explainability_score(chain),
    }


def explain_reconciliation(db: Session, org_id: str, statement_id: str) -> dict:
    report = generate_reconciliation_report(db, org_id, statement_id)
    if not report:
        return {}

    chain = []
    for step in report.get("reasoning_chain", []):
        chain.append({
            "step": step.get("step"),
            "rule": step.get("rule"),
            "description": step.get("description"),
            "severity": step.get("severity"),
            "impact": step.get("impact"),
            "confidence": 0.95,
            "recommendation": _recon_recommendation(step.get("rule", "")),
        })

    return {
        "score": report.get("overall_score"),
        "report": report,
        "reasoning_chain": chain,
        "explainability_score": _compute_explainability_score(chain),
    }


def explain_transaction(db: Session, transaction_id: str) -> dict:
    tx = db.query(models.Transaction).filter(
        models.Transaction.id == transaction_id,
    ).first()
    if not tx:
        return {}

    anomalies = db.query(models.Anomaly).filter(
        models.Anomaly.transaction_id == transaction_id,
    ).all()

    return {
        "transaction": {
            "id": tx.id,
            "vendor": tx.vendor_name,
            "invoice": tx.invoice_no,
            "amount": tx.total_amount,
            "gst": tx.gst_amount,
            "type": tx.transaction_type.value,
            "date": tx.date.isoformat() if tx.date else None,
            "confidence": tx.extraction_confidence,
        },
        "anomalies": [
            {
                "id": a.id,
                "rule": a.rule_id,
                "description": a.description,
                "severity": a.severity.value,
                "resolved": a.resolved,
                "remediation": a.remediation_suggestion,
            }
            for a in anomalies
        ],
        "anomaly_count": len(anomalies),
        "unresolved_count": sum(1 for a in anomalies if not a.resolved),
    }


def _get_transactions_for_rule(db: Session, org_id: str, month: str, rule_id: str) -> list:
    from sqlalchemy import extract
    try:
        y, m = month.split("-")
    except (ValueError, AttributeError):
        return []

    q = db.query(models.Transaction).filter(
        models.Transaction.org_id == org_id,
        extract("year", models.Transaction.date) == int(y),
        extract("month", models.Transaction.date) == int(m),
    )

    if rule_id == "MISSING_GSTIN":
        q = q.filter(models.Transaction.gstin.is_(None))
    elif rule_id == "REVENUE_ANOMALY":
        q = q.filter(models.Transaction.total_amount > 500000,
                     models.Transaction.transaction_type == models.TransactionType.SALE)
    elif rule_id == "VENDOR_CONCENTRATION":
        q = q.order_by(models.Transaction.total_amount.desc()).limit(10)
    elif rule_id == "TAX_MISMATCH":
        anom_tx_ids = db.query(models.Anomaly.transaction_id).filter(
            models.Anomaly.org_id == org_id,
            models.Anomaly.rule_id.in_(["RULE_GST_MISMATCH", "RULE_HSN_MISMATCH"]),
        ).subquery()
        q = q.filter(models.Transaction.id.in_(anom_tx_ids))
    else:
        anom_tx_ids = db.query(models.Anomaly.transaction_id).filter(
            models.Anomaly.org_id == org_id,
            models.Anomaly.rule_id == rule_id,
        ).subquery()
        q = q.filter(models.Transaction.id.in_(anom_tx_ids))

    return q.limit(10).all()


def _get_anomalies_for_rule(db: Session, org_id: str, month: str, rule_id: str) -> list:
    from sqlalchemy import extract
    try:
        y, m = month.split("-")
    except (ValueError, AttributeError):
        return []

    rule_map = {
        "MISSING_GSTIN": "RULE_MISSING_GSTIN",
        "DUPLICATE_INVOICES": "RULE_DUPLICATE_INVOICE",
        "ABNORMAL_SPENDING": "RULE_ABNORMAL_SPENDING",
        "REVENUE_ANOMALY": "RULE_REVENUE_SPIKE",
        "VENDOR_CONCENTRATION": "RULE_UNUSUAL_SUPPLIER",
        "TAX_MISMATCH": None,
        "FILING_RISK": None,
    }

    db_rule = rule_map.get(rule_id)
    if db_rule:
        return db.query(models.Anomaly).filter(
            models.Anomaly.org_id == org_id,
            models.Anomaly.rule_id == db_rule,
            extract("year", models.Anomaly.created_at) == int(y),
            extract("month", models.Anomaly.created_at) == int(m),
        ).limit(10).all()

    if rule_id == "TAX_MISMATCH":
        return db.query(models.Anomaly).filter(
            models.Anomaly.org_id == org_id,
            models.Anomaly.rule_id.in_(["RULE_GST_MISMATCH", "RULE_HSN_MISMATCH"]),
            extract("year", models.Anomaly.created_at) == int(y),
            extract("month", models.Anomaly.created_at) == int(m),
        ).limit(10).all()

    return []


def _confidence_for_rule(rule_id: str, step: dict) -> float:
    factual_rules = {"MISSING_GSTIN", "DUPLICATE_INVOICES", "TAX_MISMATCH", "REVENUE_ANOMALY"}
    inferential_rules = {"VENDOR_CONCENTRATION", "ABNORMAL_SPENDING", "FILING_RISK"}
    if rule_id in factual_rules:
        return 0.95
    if rule_id in inferential_rules:
        return 0.80
    return 0.70


def _recon_recommendation(rule: str) -> str:
    recommendations = {
        "MATCH_RATE": "Upload all bank statements for the period and ensure proper invoice matching.",
        "MISSING_INVOICES": "Contact vendors for missing invoices. Request duplicate copies.",
        "DUPLICATE_PAYMENTS": "Verify both transactions. Request refund if duplicate payment confirmed.",
    }
    return recommendations.get(rule, "Review reconciliation details and take corrective action.")


def _compute_explainability_score(chain: list) -> float:
    """
    How well-explained is this result? 0-100 based on:
    - How many steps have source transactions
    - How many steps have recommendations
    """
    if not chain:
        return 0.0
    with_sources = sum(1 for s in chain if s.get("source_transactions") or s.get("source_anomalies"))
    with_recommendations = sum(1 for s in chain if s.get("recommendation"))
    score = ((with_sources / len(chain)) * 60 + (with_recommendations / len(chain)) * 40)
    return round(score, 1)
