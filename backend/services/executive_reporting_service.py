import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import desc, extract
import models

logger = logging.getLogger(__name__)


def get_compliance_posture(db: Session, org_id: str) -> dict:
    latest_risk = db.query(models.RiskScore).filter(
        models.RiskScore.org_id == org_id,
    ).order_by(models.RiskScore.created_at.desc()).first()

    latest_filing = db.query(models.FilingReadiness).filter(
        models.FilingReadiness.org_id == org_id,
    ).order_by(models.FilingReadiness.created_at.desc()).first()

    open_anomalies = db.query(models.Anomaly).filter(
        models.Anomaly.org_id == org_id,
        models.Anomaly.resolved == False,
    ).count()

    open_workflows = db.query(models.WorkflowInstance).filter(
        models.WorkflowInstance.org_id == org_id,
        models.WorkflowInstance.is_open == True,
    ).count()

    open_tasks = db.query(models.Task).filter(
        models.Task.org_id == org_id,
        models.Task.status == models.TaskStatus.OPEN,
    ).count()

    return {
        "current_risk_score": latest_risk.overall_score if latest_risk else None,
        "current_filing_readiness": latest_filing.overall_score if latest_filing else None,
        "open_anomalies": open_anomalies,
        "open_workflows": open_workflows,
        "open_tasks": open_tasks,
        "status": _overall_status(latest_risk.overall_score if latest_risk else 100,
                                  open_anomalies, open_workflows),
    }


def get_risk_trends(db: Session, org_id: str, months: int = 6) -> list[dict]:
    scores = (
        db.query(models.RiskScore)
        .filter(models.RiskScore.org_id == org_id)
        .order_by(models.RiskScore.created_at.desc())
        .limit(months)
        .all()
    )
    scores.reverse()
    return [
        {"month": s.month, "score": s.overall_score,
         "label": _risk_label(s.overall_score)}
        for s in scores
    ]


def get_filing_readiness_trend(db: Session, org_id: str, months: int = 6) -> list[dict]:
    records = (
        db.query(models.FilingReadiness)
        .filter(models.FilingReadiness.org_id == org_id)
        .order_by(models.FilingReadiness.created_at.desc())
        .limit(months)
        .all()
    )
    records.reverse()
    return [
        {"month": r.month, "score": r.overall_score,
         "missing_docs": r.missing_document_count,
         "open_anomalies": r.outstanding_anomaly_count}
        for r in records
    ]


def get_unresolved_issues(db: Session, org_id: str, limit: int = 20) -> dict:
    anomalies = db.query(models.Anomaly).filter(
        models.Anomaly.org_id == org_id,
        models.Anomaly.resolved == False,
    ).order_by(models.Anomaly.severity).limit(limit).all()

    workflows = db.query(models.WorkflowInstance).filter(
        models.WorkflowInstance.org_id == org_id,
        models.WorkflowInstance.is_open == True,
    ).order_by(models.WorkflowInstance.priority).limit(limit).all()

    return {
        "anomalies": [
            {
                "id": a.id,
                "rule": a.rule_id,
                "severity": a.severity.value if a.severity else "medium",
                "description": a.description,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in anomalies
        ],
        "workflows": [
            {
                "id": w.id,
                "type": w.workflow_type.value if w.workflow_type else None,
                "state": w.current_state.value if w.current_state else None,
                "priority": w.priority.value if w.priority else "medium",
                "assigned_to": w.assigned_to,
                "sla_deadline": w.sla_deadline.isoformat() if w.sla_deadline else None,
                "escalated": w.escalated,
            }
            for w in workflows
        ],
        "total_anomalies": len(anomalies),
        "total_workflows": len(workflows),
    }


def get_team_workload(db: Session, org_id: str) -> list[dict]:
    users = db.query(models.User).filter(
        models.User.org_id == org_id,
    ).all()

    workload = []
    for user in users:
        open_tasks = db.query(models.Task).filter(
            models.Task.org_id == org_id,
            models.Task.assigned_to == user.id,
            models.Task.status == models.TaskStatus.OPEN,
        ).count()

        open_workflows = db.query(models.WorkflowInstance).filter(
            models.WorkflowInstance.org_id == org_id,
            models.WorkflowInstance.assigned_to == user.id,
            models.WorkflowInstance.is_open == True,
        ).count()

        overdue_tasks = db.query(models.Task).filter(
            models.Task.org_id == org_id,
            models.Task.assigned_to == user.id,
            models.Task.status == models.TaskStatus.OPEN,
            models.Task.due_date < datetime.now(timezone.utc),
        ).count()

        workload.append({
            "user_id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "open_tasks": open_tasks,
            "open_workflows": open_workflows,
            "overdue_tasks": overdue_tasks,
            "workload_score": _workload_score(open_tasks, open_workflows, overdue_tasks),
        })

    return sorted(workload, key=lambda x: -x["workload_score"])


def get_volume_metrics(db: Session, org_id: str) -> dict:
    now = datetime.now(timezone.utc)
    this_month = now.month
    this_year = now.year

    txns_this_month = db.query(models.Transaction).filter(
        models.Transaction.org_id == org_id,
        extract("year", models.Transaction.date) == this_year,
        extract("month", models.Transaction.date) == this_month,
    ).count()

    docs_this_month = db.query(models.Document).filter(
        models.Document.org_id == org_id,
        extract("year", models.Document.uploaded_at) == this_year,
        extract("month", models.Document.uploaded_at) == this_month,
    ).count()

    return {
        "transactions_this_month": txns_this_month,
        "documents_uploaded_this_month": docs_this_month,
        "total_documents": db.query(models.Document).filter(models.Document.org_id == org_id).count(),
        "total_transactions": db.query(models.Transaction).filter(models.Transaction.org_id == org_id).count(),
        "total_anomalies_detected": db.query(models.Anomaly).filter(models.Anomaly.org_id == org_id).count(),
    }


def _overall_status(risk_score: float, open_anomalies: int, open_workflows: int) -> str:
    if risk_score >= 80 and open_anomalies == 0 and open_workflows == 0:
        return "healthy"
    if risk_score >= 60 and open_anomalies <= 5:
        return "moderate"
    return "needs_attention"


def _risk_label(score: float) -> str:
    if score >= 80:
        return "Healthy"
    if score >= 60:
        return "Moderate"
    if score >= 40:
        return "At Risk"
    return "Critical"


def _workload_score(open_tasks: int, open_workflows: int, overdue_tasks: int) -> float:
    return round(open_tasks * 2 + open_workflows * 3 + overdue_tasks * 5, 1)
