import logging
import re
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import extract, desc
import models
from services.risk_scoring_service import compute_risk_score, get_risk_trend
from services.vendor_intelligence_service import compute_vendor_profiles, get_risky_vendors
from services.reconciliation_intelligence_service import get_reconciliation_gaps

logger = logging.getLogger(__name__)

INTENTS = {
    "score_explanation": ["score", "dropped", "compliance", "why", "risk", "rating"],
    "gst_mismatch": ["gst", "mismatch", "tax", "rate", "hsn", "incorrect"],
    "vendor_risk": ["vendor", "supplier", "risky", "reliable", "concentration"],
    "filing_actions": ["file", "filing", "before", "prepare", "ready", "deadline"],
    "reconciliation": ["reconcile", "unmatched", "bank", "statement", "missing"],
    "trend": ["trend", "history", "over time", "improving", "worsening", "change"],
    "invoices": ["invoice", "bill", "recent", "upload", "document", "pending"],
    "forecasting": ["forecast", "predict", "next month", "projection", "estimate"],
    "anomalies": ["anomaly", "issue", "problem", "alert", "flag", "irregular"],
}


def classify_intent(query: str) -> str:
    query_lower = query.lower()
    scores = {}
    for intent, keywords in INTENTS.items():
        score = sum(1 for kw in keywords if kw in query_lower)
        if score > 0:
            scores[intent] = score
    if not scores:
        return "general"
    return max(scores, key=scores.get)


def answer_query(db: Session, org_id: str, user_id: Optional[str], query: str) -> dict:
    intent = classify_intent(query)
    sources = []
    response_text = ""
    confidence = 0.8

    if intent == "score_explanation":
        response_text, sources, confidence = _handle_score_explanation(db, org_id, query)
    elif intent == "gst_mismatch":
        response_text, sources, confidence = _handle_gst_mismatch(db, org_id)
    elif intent == "vendor_risk":
        response_text, sources, confidence = _handle_vendor_risk(db, org_id)
    elif intent == "filing_actions":
        response_text, sources, confidence = _handle_filing_actions(db, org_id)
    elif intent == "reconciliation":
        response_text, sources, confidence = _handle_reconciliation(db, org_id)
    elif intent == "trend":
        response_text, sources, confidence = _handle_trend(db, org_id)
    elif intent == "invoices":
        response_text, sources, confidence = _handle_invoices(db, org_id)
    elif intent == "anomalies":
        response_text, sources, confidence = _handle_anomalies(db, org_id)
    else:
        response_text, sources, confidence = _handle_general(db, org_id)

    log_entry = models.CopilotQuery(
        org_id=org_id,
        user_id=user_id,
        query_text=query,
        intent=intent,
        response_text=response_text,
        sources=sources,
        confidence=confidence,
    )
    db.add(log_entry)
    db.commit()

    return {
        "answer": response_text,
        "intent": intent,
        "confidence": confidence,
        "sources": sources,
        "actions": _extract_actions(response_text),
    }


def get_suggestions(db: Session, org_id: str) -> list[str]:
    gaps = get_reconciliation_gaps(db, org_id)
    suggestions = []

    if gaps["total_unmatched"] > 0:
        suggestions.append(f"I have {gaps['total_unmatched']} unmatched bank transactions. Why?")
    if gaps["total_missing_invoices"] > 0:
        suggestions.append("Are any invoices missing from my records?")

    recent_anomalies = db.query(models.Anomaly).filter(
        models.Anomaly.org_id == org_id,
        models.Anomaly.resolved == False,
    ).count()
    if recent_anomalies > 0:
        suggestions.append(f"What are my {recent_anomalies} outstanding anomalies?")

    suggestions.extend([
        "Why did my compliance score drop this month?",
        "Which vendors create the highest risk?",
        "What actions should I take before filing?",
        "Show me invoices with GST mismatches.",
    ])
    return suggestions[:5]


def _handle_score_explanation(db: Session, org_id: str, query: str) -> tuple:
    month_match = re.search(r'(\d{4}-\d{2})', query)
    month = month_match.group(1) if month_match else None

    if not month:
        latest = db.query(models.RiskScore).filter(
            models.RiskScore.org_id == org_id,
        ).order_by(models.RiskScore.created_at.desc()).first()
        month = latest.month if latest else None

    if month:
        result = compute_risk_score(db, org_id, month)
        chain = result.get("reasoning_chain", [])
        dims = result.get("dimensions", {})

        lines = [f"Your compliance score is **{result['overall_score']}/100** ({result['label']})."]
        for r in chain:
            lines.append(f"- {r['description']} (impact: {r.get('impact', 'N/A')})")

        lines.append(f"\nRecommended actions:")
        for a in result.get("improvement_actions", []):
            lines.append(f"- {a['action']} ({a['potential_improvement']})")

        sources = [{"type": "risk_score", "month": month, "score": result["overall_score"]}]
        sources.extend({"type": "rule", "rule": r["rule"], "severity": r["severity"]} for r in chain)
        return "\n".join(lines), sources, 0.9

    return "I couldn't find a risk score for this period. Try uploading some invoices first.", [], 0.5


def _handle_gst_mismatch(db: Session, org_id: str) -> tuple:
    mismatches = db.query(models.Anomaly).join(models.Transaction).filter(
        models.Anomaly.org_id == org_id,
        models.Anomaly.rule_id.in_(["RULE_GST_MISMATCH", "RULE_HSN_MISMATCH"]),
        models.Anomaly.resolved == False,
    ).order_by(models.Anomaly.created_at.desc()).limit(10).all()

    if not mismatches:
        return "No GST mismatches found. Your tax filings look clean.", [], 0.95

    lines = [f"Found **{len(mismatches)}** unresolved GST issues:"]
    sources = []
    for a in mismatches:
        tx = a.transaction
        vendor = tx.vendor_name if tx else "Unknown"
        inv = tx.invoice_no if tx else "N/A"
        rule = "GST rate mismatch" if a.rule_id == "RULE_GST_MISMATCH" else "HSN code mismatch"
        lines.append(f"- {rule} on {vendor} (Invoice: {inv}) — {a.description}")
        sources.append({"type": "anomaly", "id": a.id, "transaction_id": a.transaction_id, "rule": a.rule_id})

    lines.append("\n**Recommended**: Verify GST rates and HSN codes with suppliers before filing.")
    return "\n".join(lines), sources, 0.9


def _handle_vendor_risk(db: Session, org_id: str) -> tuple:
    risky = get_risky_vendors(db, org_id)
    top = _get_sorted_vendors(db, org_id)[:5]

    lines = []
    sources = []

    if risky:
        lines.append(f"**{len(risky)} high-risk vendors detected:**")
        for v in risky:
            lines.append(f"- {v['vendor_name']}: reliability {v['reliability_score']}/100, {v['anomaly_count']} anomalies")
            sources.append({"type": "vendor", "name": v["vendor_name"], "risk_level": v["risk_level"]})

    if top:
        lines.append(f"\n**Top vendors by spend:**")
        for v in top:
            lines.append(f"- {v['vendor_name']}: ₹{v['total_amount']:,.2f} ({v['total_transactions']} transactions)")

    if not lines:
        return "No vendor data available yet.", [], 0.5

    lines.append("\n**Recommended**: Diversify suppliers if any single vendor exceeds 30% of total spend.")
    return "\n".join(lines), sources, 0.85


def _handle_filing_actions(db: Session, org_id: str) -> tuple:
    from services.filing_readiness_service import compute_filing_readiness
    now = datetime.now()
    month = f"{now.year}-{now.month:02d}"
    readiness = compute_filing_readiness(db, org_id, month)

    lines = [f"**Filing Readiness: {readiness['overall_score']}/100** ({readiness['label']})"]
    sources = []

    if readiness.get("blockers"):
        lines.append(f"\n**{len(readiness['blockers'])} blockers found:**")
        for b in readiness["blockers"]:
            lines.append(f"- {b['description']}")
            sources.append({"type": "blocker", "description": b["description"]})

    if readiness.get("checklist"):
        lines.append(f"\n**Checklist ({readiness['completed_items']}/{readiness['total_items']}):**")
        for item in readiness["checklist"]:
            status = "✅" if item["done"] else "⬜"
            lines.append(f"{status} {item['description']}")

    lines.append(f"\n**Anomalies**: {readiness['anomaly_summary']['total']} total, {readiness['anomaly_summary']['unresolved']} unresolved")
    return "\n".join(lines), sources, 0.9


def _handle_reconciliation(db: Session, org_id: str) -> tuple:
    gaps = get_reconciliation_gaps(db, org_id)
    lines = []
    sources = []

    if gaps["total_statements"] == 0:
        return "No bank statements uploaded yet. Upload one to start reconciliation.", [], 0.5

    lines.append(f"**Reconciliation Status:**")
    lines.append(f"- {gaps['total_matched']} matched, {gaps['total_unmatched']} unmatched across {gaps['total_statements']} statements")
    lines.append(f"- {gaps['total_missing_invoices']} potentially missing invoices")
    lines.append(f"- {gaps['total_duplicate_payments']} potential duplicate payments")

    if gaps["months_with_gaps"]:
        lines.append(f"\n**Months needing attention:**")
        for m in gaps["months_with_gaps"][:5]:
            lines.append(f"- {m['month'] or 'Unknown'}: {m['unmatched']} unmatched")
            sources.append({"type": "reconciliation", "statement_id": m["statement_id"], "month": m["month"]})

    return "\n".join(lines), sources, 0.85


def _handle_trend(db: Session, org_id: str) -> tuple:
    trend = get_risk_trend(db, org_id)
    if not trend:
        return "Not enough data for trend analysis yet. Keep uploading invoices!", [], 0.5

    scores = [t["score"] for t in trend]
    direction = "improving" if len(scores) > 1 and scores[-1] > scores[0] else "declining" if len(scores) > 1 and scores[-1] < scores[0] else "stable"

    lines = [f"Your compliance trend is **{direction}** over the last {len(trend)} months."]
    sources = []
    for t in trend:
        lines.append(f"- {t['month']}: {t['score']}/100 ({t['label']})")
        sources.append({"type": "trend", "month": t["month"], "score": t["score"]})

    return "\n".join(lines), sources, 0.85


def _handle_invoices(db: Session, org_id: str) -> tuple:
    recent = db.query(models.Document).filter(
        models.Document.org_id == org_id,
    ).order_by(models.Document.uploaded_at.desc()).limit(10).all()

    if not recent:
        return "No invoices uploaded yet.", [], 0.5

    lines = [f"**{len(recent)} most recent documents:**"]
    sources = []
    for d in recent:
        status_icon = "✅" if d.status == "DONE" else "❌" if d.status == "FAILED" else "⏳"
        lines.append(f"{status_icon} {d.filename} — {d.status}")
        sources.append({"type": "document", "id": d.id, "filename": d.filename, "status": d.status.value})

    return "\n".join(lines), sources, 0.9


def _handle_anomalies(db: Session, org_id: str) -> tuple:
    anoms = db.query(models.Anomaly).filter(
        models.Anomaly.org_id == org_id,
        models.Anomaly.resolved == False,
    ).order_by(models.Anomaly.severity).limit(10).all()

    if not anoms:
        return "No unresolved anomalies. Your compliance looks clean!", [], 0.95

    by_severity = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for a in anoms:
        by_severity[a.severity.value] = by_severity.get(a.severity.value, 0) + 1

    lines = [f"**{len(anoms)} unresolved anomalies:**"]
    for sev, count in sorted(by_severity.items()):
        if count > 0:
            lines.append(f"- {sev}: {count}")

    lines.append("\n**Most recent:**")
    sources = []
    for a in anoms[:5]:
        tx = a.transaction
        vendor = tx.vendor_name if tx else "Unknown"
        lines.append(f"- {a.rule_id}: {a.description} ({vendor})")
        sources.append({"type": "anomaly", "id": a.id, "rule": a.rule_id, "severity": a.severity.value})

    return "\n".join(lines), sources, 0.9


def _handle_general(db: Session, org_id: str) -> tuple:
    tx_count = db.query(models.Transaction).filter(models.Transaction.org_id == org_id).count()
    anom_count = db.query(models.Anomaly).filter(models.Anomaly.org_id == org_id, models.Anomaly.resolved == False).count()
    doc_count = db.query(models.Document).filter(models.Document.org_id == org_id).count()

    return (
        f"I can help with compliance questions. Here's your current status:\n"
        f"- **{doc_count}** documents uploaded\n"
        f"- **{tx_count}** transactions processed\n"
        f"- **{anom_count}** unresolved anomalies\n\n"
        f"Try asking:\n"
        f"- \"Why did my score drop?\"\n"
        f"- \"Show GST mismatches\"\n"
        f"- \"Which vendors are risky?\"\n"
        f"- \"What to do before filing?\"",
        [{"type": "summary", "documents": doc_count, "transactions": tx_count, "anomalies": anom_count}],
        0.95,
    )


def _get_sorted_vendors(db: Session, org_id: str) -> list:
    try:
        return compute_vendor_profiles(db, org_id)
    except Exception:
        return []


def _extract_actions(text: str) -> list:
    actions = []
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("**Recommended**") or line.startswith("**Recommended**"):
            actions.append(line.replace("**", ""))
    return actions
