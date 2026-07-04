import logging
from sqlalchemy.orm import Session
from sqlalchemy import extract
import models
from services.risk_scoring_service import compute_risk_score

logger = logging.getLogger(__name__)


def compute_filing_readiness(db: Session, org_id: str, month: str) -> dict:
    try:
        y, m = month.split("-")
        year, month_num = int(y), int(m)
    except (ValueError, TypeError):
        return {"error": "Invalid month format. Use YYYY-MM"}

    anomaly_summary = _get_anomaly_summary(db, org_id, year, month_num)
    document_summary = _get_document_summary(db, org_id, year, month_num)
    reconciliation_summary = _get_reconciliation_summary(db, org_id, month)
    risk = compute_risk_score(db, org_id, month)

    blockers = []
    checklist = []

    if anomaly_summary["unresolved"] > 0:
        blockers.append({
            "type": "anomalies",
            "description": f"{anomaly_summary['unresolved']} unresolved anomalies need attention",
            "severity": "critical" if anomaly_summary["critical"] > 0 else "high",
        })

    if document_summary["failed"] > 0:
        blockers.append({
            "type": "failed_documents",
            "description": f"{document_summary['failed']} documents failed processing",
            "severity": "high",
        })

    if reconciliation_summary["unmatched"] > 0:
        blockers.append({
            "type": "unreconciled",
            "description": f"{reconciliation_summary['unmatched']} bank transactions unmatched",
            "severity": "medium",
        })

    if risk.get("overall_score", 100) < 60:
        blockers.append({
            "type": "risk_score",
            "description": f"Compliance risk score is {risk.get('overall_score', 0)}/100 — below threshold",
            "severity": "high",
        })

    checklist_items = _build_checklist(db, org_id, year, month_num, anomaly_summary,
                                       document_summary, reconciliation_summary)

    completed = sum(1 for c in checklist_items if c["done"])
    total = len(checklist_items)
    overall_score = round((completed / max(total, 1)) * 100, 1)

    score_record = models.FilingReadiness(
        org_id=org_id,
        month=month,
        overall_score=overall_score,
        missing_document_count=document_summary["failed"],
        outstanding_anomaly_count=anomaly_summary["unresolved"],
        reconciliation_gap_count=reconciliation_summary["unmatched"],
        blockers=blockers,
        checklist=checklist_items,
    )
    db.add(score_record)
    db.commit()

    return {
        "overall_score": overall_score,
        "label": _label(overall_score),
        "month": month,
        "blockers": blockers,
        "checklist": checklist_items,
        "completed_items": completed,
        "total_items": total,
        "anomaly_summary": anomaly_summary,
        "document_summary": document_summary,
        "reconciliation_summary": reconciliation_summary,
        "risk_score": risk.get("overall_score", 100),
    }


def _get_anomaly_summary(db: Session, org_id: str, year: int, month: int) -> dict:
    anomalies = db.query(models.Anomaly).filter(
        models.Anomaly.org_id == org_id,
        extract("year", models.Anomaly.created_at) == year,
        extract("month", models.Anomaly.created_at) == month,
    ).all()

    total = len(anomalies)
    unresolved = sum(1 for a in anomalies if not a.resolved)
    critical = sum(1 for a in anomalies if not a.resolved and a.severity == models.AnomalySeverity.CRITICAL)
    high = sum(1 for a in anomalies if not a.resolved and a.severity == models.AnomalySeverity.HIGH)

    return {
        "total": total,
        "unresolved": unresolved,
        "critical": critical,
        "high": high,
    }


def _get_document_summary(db: Session, org_id: str, year: int, month: int) -> dict:
    docs = db.query(models.Document).filter(
        models.Document.org_id == org_id,
        extract("year", models.Document.uploaded_at) == year,
        extract("month", models.Document.uploaded_at) == month,
    ).all()

    return {
        "total": len(docs),
        "done": sum(1 for d in docs if d.status == models.DocStatus.DONE),
        "failed": sum(1 for d in docs if d.status == models.DocStatus.FAILED),
        "processing": sum(1 for d in docs if d.status in (models.DocStatus.PROCESSING, models.DocStatus.UPLOADED)),
    }


def _get_reconciliation_summary(db: Session, org_id: str, month: str) -> dict:
    stmts = db.query(models.BankStatement).filter(
        models.BankStatement.org_id == org_id,
        models.BankStatement.statement_month == month,
    ).all()

    total_matched = 0
    total_unmatched = 0
    for stmt in stmts:
        matched = db.query(models.BankTransaction).filter(
            models.BankTransaction.statement_id == stmt.id,
            models.BankTransaction.matched_transaction_id.isnot(None),
        ).count()
        total_bank = db.query(models.BankTransaction).filter(
            models.BankTransaction.statement_id == stmt.id,
        ).count()
        total_matched += matched
        total_unmatched += (total_bank - matched)

    return {
        "statements": len(stmts),
        "matched": total_matched,
        "unmatched": total_unmatched,
    }


def _build_checklist(db, org_id, year, month, anomaly_summary, doc_summary, recon_summary) -> list:
    items = []

    items.append({
        "id": "resolve_critical_anomalies",
        "description": "Resolve all critical anomalies",
        "done": anomaly_summary["critical"] == 0,
        "category": "anomalies",
    })
    items.append({
        "id": "resolve_high_anomalies",
        "description": "Resolve high-severity anomalies",
        "done": anomaly_summary["high"] == 0,
        "category": "anomalies",
    })
    items.append({
        "id": "all_anomalies_resolved",
        "description": "All anomalies resolved",
        "done": anomaly_summary["unresolved"] == 0,
        "category": "anomalies",
    })

    items.append({
        "id": "no_failed_docs",
        "description": "Re-process all failed documents",
        "done": doc_summary["failed"] == 0,
        "category": "documents",
    })
    items.append({
        "id": "docs_processing",
        "description": "Wait for all documents to finish processing",
        "done": doc_summary["processing"] == 0,
        "category": "documents",
    })

    items.append({
        "id": "bank_reconciled",
        "description": "Reconcile all bank transactions",
        "done": recon_summary["unmatched"] == 0,
        "category": "reconciliation",
    })

    uploads = db.query(models.Document).filter(
        models.Document.org_id == org_id,
        extract("year", models.Document.uploaded_at) == year,
        extract("month", models.Document.uploaded_at) == month,
    ).count()

    items.append({
        "id": "uploads_exist",
        "description": "Upload at least one invoice for the period",
        "done": uploads > 0,
        "category": "documents",
    })

    tx_count = db.query(models.Transaction).filter(
        models.Transaction.org_id == org_id,
        extract("year", models.Transaction.date) == year,
        extract("month", models.Transaction.date) == month,
    ).count()

    items.append({
        "id": "transactions_verified",
        "description": "Verify extracted transaction data",
        "done": tx_count > 0,
        "category": "transactions",
    })

    return items


def _label(score: float) -> str:
    if score >= 80:
        return "Ready to File"
    if score >= 60:
        return "Almost Ready"
    if score >= 40:
        return "Needs Work"
    return "Not Ready"
