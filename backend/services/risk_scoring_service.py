import logging
from sqlalchemy.orm import Session
from sqlalchemy import extract
import models

logger = logging.getLogger(__name__)

WEIGHTS = {
    "missing_gstin": 0.15,
    "duplicate_invoice": 0.15,
    "abnormal_spending": 0.10,
    "revenue_anomaly": 0.15,
    "vendor_concentration": 0.10,
    "tax_mismatch": 0.20,
    "filing_risk": 0.15,
}


def compute_risk_score(db: Session, org_id: str, month: str) -> dict:
    try:
        y, m = month.split("-")
        year, month_num = int(y), int(m)
    except (ValueError, TypeError):
        return {"error": "Invalid month format. Use YYYY-MM"}

    txns = db.query(models.Transaction).filter(
        models.Transaction.org_id == org_id,
        extract("year", models.Transaction.date) == year,
        extract("month", models.Transaction.date) == month_num,
    ).all()

    anomalies = db.query(models.Anomaly).filter(
        models.Anomaly.org_id == org_id,
        extract("year", models.Anomaly.created_at) == year,
        extract("month", models.Anomaly.created_at) == month_num,
    ).all()

    dimensions = {}
    reasoning = []

    dimensions["missing_gstin"], r1 = _score_missing_gstin(txns)
    reasoning.extend(r1)
    dimensions["duplicate_invoice"], r2 = _score_duplicate_invoices(anomalies)
    reasoning.extend(r2)
    dimensions["abnormal_spending"], r3 = _score_abnormal_spending(anomalies)
    reasoning.extend(r3)
    dimensions["revenue_anomaly"], r4 = _score_revenue_anomalies(anomalies)
    reasoning.extend(r4)
    dimensions["vendor_concentration"], r5, vendor_info = _score_vendor_concentration(txns)
    reasoning.extend(r5)
    dimensions["tax_mismatch"], r6 = _score_tax_mismatch(anomalies)
    reasoning.extend(r6)
    dimensions["filing_risk"], r7 = _score_filing_risk(db, org_id, year, month_num)
    reasoning.extend(r7)

    weighted_risk = sum(
        dimensions[k] * WEIGHTS[k] for k in WEIGHTS
    )
    overall_score = max(0, round(100 - weighted_risk, 1))
    overall_score = min(100, overall_score)

    score_record = models.RiskScore(
        org_id=org_id,
        month=month,
        overall_score=overall_score,
        missing_gstin_score=dimensions["missing_gstin"],
        duplicate_invoice_score=dimensions["duplicate_invoice"],
        abnormal_spending_score=dimensions["abnormal_spending"],
        revenue_anomaly_score=dimensions["revenue_anomaly"],
        vendor_concentration_score=dimensions["vendor_concentration"],
        tax_mismatch_score=dimensions["tax_mismatch"],
        filing_risk_score=dimensions["filing_risk"],
        reasoning_chain=reasoning,
    )
    db.add(score_record)
    db.commit()

    return {
        "overall_score": overall_score,
        "label": _score_label(overall_score),
        "dimensions": dimensions,
        "reasoning_chain": reasoning,
        "improvement_actions": _build_improvement_actions(dimensions, reasoning),
    }


def get_risk_trend(db: Session, org_id: str, months: int = 6) -> list[dict]:
    scores = (
        db.query(models.RiskScore)
        .filter(models.RiskScore.org_id == org_id)
        .order_by(models.RiskScore.created_at.desc())
        .limit(months)
        .all()
    )
    scores.reverse()
    return [
        {"month": s.month, "score": s.overall_score, "label": _score_label(s.overall_score)}
        for s in scores
    ]


def _score_missing_gstin(txns: list) -> tuple:
    if not txns:
        return 0.0, []
    missing = sum(1 for t in txns if not t.gstin)
    rate = missing / len(txns)
    raw_score = min(100, rate * 100)
    severity = "critical" if rate > 0.3 else "high" if rate > 0.1 else "medium" if rate > 0 else "low"
    reasoning = []
    if missing > 0:
        reasoning.append({
            "step": 1,
            "rule": "MISSING_GSTIN",
            "description": f"{missing}/{len(txns)} transactions missing vendor GSTIN ({rate*100:.0f}%)",
            "severity": severity,
            "impact": round(-raw_score * WEIGHTS["missing_gstin"], 1),
            "recommendation": "Request corrected invoices from vendors with missing GSTIN for ITC eligibility.",
        })
    return raw_score, reasoning


def _score_duplicate_invoices(anomalies: list) -> tuple:
    dups = [a for a in anomalies if a.rule_id == "RULE_DUPLICATE_INVOICE" and not a.resolved]
    count = len(dups)
    raw_score = min(100, count * 20)
    reasoning = []
    if count > 0:
        reasoning.append({
            "step": 2,
            "rule": "DUPLICATE_INVOICES",
            "description": f"{count} unresolved duplicate invoice anomalies",
            "severity": "critical" if count > 3 else "high",
            "impact": round(-raw_score * WEIGHTS["duplicate_invoice"], 1),
            "recommendation": "Resolve duplicate invoice anomalies. Verify and remove confirmed duplicates.",
        })
    return raw_score, reasoning


def _score_abnormal_spending(anomalies: list) -> tuple:
    abnormal = [a for a in anomalies if a.rule_id == "RULE_ABNORMAL_SPENDING" and not a.resolved]
    count = len(abnormal)
    raw_score = min(100, count * 15)
    reasoning = []
    if count > 0:
        reasoning.append({
            "step": 3,
            "rule": "ABNORMAL_SPENDING",
            "description": f"{count} transactions with abnormal spending patterns",
            "severity": "medium",
            "impact": round(-raw_score * WEIGHTS["abnormal_spending"], 1),
            "recommendation": "Review flagged transactions for accuracy. Verify with supporting documents.",
        })
    return raw_score, reasoning


def _score_revenue_anomalies(anomalies: list) -> tuple:
    spikes = [a for a in anomalies if a.rule_id == "RULE_REVENUE_SPIKE" and not a.resolved]
    count = len(spikes)
    raw_score = min(100, count * 20)
    reasoning = []
    if count > 0:
        reasoning.append({
            "step": 4,
            "rule": "REVENUE_ANOMALY",
            "description": f"{count} revenue spike anomalies detected",
            "severity": "medium" if count > 2 else "low",
            "impact": round(-raw_score * WEIGHTS["revenue_anomaly"], 1),
            "recommendation": "Review large transactions. Large spikes may attract GST department scrutiny.",
        })
    return raw_score, reasoning


def _score_vendor_concentration(txns: list) -> tuple:
    if not txns:
        return 0.0, [], {}

    vendor_totals = {}
    for t in txns:
        name = t.vendor_name or "Unknown"
        vendor_totals[name] = vendor_totals.get(name, 0) + abs(t.total_amount)

    total = sum(vendor_totals.values())
    if total == 0:
        return 0.0, [], {}

    sorted_amounts = sorted(vendor_totals.values(), reverse=True)
    top_share = sorted_amounts[0] / total
    top3_share = sum(sorted_amounts[:3]) / total

    gini = _gini_coefficient(sorted_amounts)
    raw_score = min(100, gini * 100)
    if top_share > 0.5:
        raw_score = max(raw_score, 70)
    elif top_share > 0.3:
        raw_score = max(raw_score, 40)

    reasoning = []
    if top_share > 0.3:
        top_vendor = sorted(vendor_totals.items(), key=lambda x: -x[1])[0]
        reasoning.append({
            "step": 5,
            "rule": "VENDOR_CONCENTRATION",
            "description": f"Top vendor ({top_vendor[0]}) represents {top_share*100:.0f}% of total spend",
            "severity": "critical" if top_share > 0.5 else "high" if top_share > 0.3 else "medium",
            "impact": round(-raw_score * WEIGHTS["vendor_concentration"], 1),
            "recommendation": "Diversify supplier base. Consider splitting orders across multiple vendors to reduce dependency.",
        })

    return raw_score, reasoning, {"top_share": top_share, "top3_share": top3_share}


def _score_tax_mismatch(anomalies: list) -> tuple:
    tax_anoms = [a for a in anomalies if a.rule_id in ("RULE_GST_MISMATCH", "RULE_HSN_MISMATCH") and not a.resolved]
    count = len(tax_anoms)
    raw_score = min(100, count * 15)
    reasoning = []
    if count > 0:
        gst_count = sum(1 for a in tax_anoms if a.rule_id == "RULE_GST_MISMATCH")
        hsn_count = sum(1 for a in tax_anoms if a.rule_id == "RULE_HSN_MISMATCH")
        reasoning.append({
            "step": 6,
            "rule": "TAX_MISMATCH",
            "description": f"{gst_count} GST rate mismatches and {hsn_count} HSN code mismatches",
            "severity": "high" if count > 5 else "medium",
            "impact": round(-raw_score * WEIGHTS["tax_mismatch"], 1),
            "recommendation": "Verify GST rates and HSN codes with suppliers. Correct invoices before filing.",
        })
    return raw_score, reasoning


def _score_filing_risk(db: Session, org_id: str, year: int, month_num: int) -> tuple:
    month_str = f"{year}-{month_num:02d}"
    total_txns = db.query(models.Transaction).filter(
        models.Transaction.org_id == org_id,
        extract("year", models.Transaction.date) == year,
        extract("month", models.Transaction.date) == month_num,
    ).count()

    stmts = db.query(models.BankStatement).filter(
        models.BankStatement.org_id == org_id,
        models.BankStatement.statement_month == month_str,
    ).all()

    total_bank = 0
    matched = 0
    for stmt in stmts:
        total_bank += db.query(models.BankTransaction).filter(
            models.BankTransaction.statement_id == stmt.id,
        ).count()
        matched += db.query(models.BankTransaction).filter(
            models.BankTransaction.statement_id == stmt.id,
            models.BankTransaction.matched_transaction_id.isnot(None),
        ).count()

    if total_txns == 0:
        return 0.0, []

    unreconciled = total_txns - matched
    gap_ratio = unreconciled / total_txns
    raw_score = min(100, gap_ratio * 100)

    reasoning = []
    if gap_ratio > 0.1:
        reasoning.append({
            "step": 7,
            "rule": "FILING_RISK",
            "description": f"{unreconciled}/{total_txns} transactions unreconciled with bank statements ({gap_ratio*100:.0f}%)",
            "severity": "critical" if gap_ratio > 0.3 else "high" if gap_ratio > 0.1 else "medium",
            "impact": round(-raw_score * WEIGHTS["filing_risk"], 1),
            "recommendation": "Upload bank statements and reconcile transactions before filing GSTR-3B.",
        })
    return raw_score, reasoning


def _gini_coefficient(values: list) -> float:
    if not values or sum(values) == 0:
        return 0.0
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    cumulative = 0
    for i, v in enumerate(sorted_vals, 1):
        cumulative += (2 * i - n - 1) * v
    gini = cumulative / (n * sum(sorted_vals))
    return max(0, min(1, gini))


def _score_label(score: float) -> str:
    if score >= 80:
        return "Healthy"
    if score >= 60:
        return "Moderate"
    if score >= 40:
        return "At Risk"
    return "Critical"


def _build_improvement_actions(dimensions: dict, reasoning: list) -> list:
    actions = []
    for r in reasoning:
        impact = abs(r.get("impact", 0))
        if impact > 0:
            actions.append({
                "action": r.get("recommendation", ""),
                "current_issue": r.get("description", ""),
                "potential_improvement": f"+{round(impact, 1)} points",
            })
    return sorted(actions, key=lambda x: -float(x["potential_improvement"].replace("+", "").replace(" points", "")))
