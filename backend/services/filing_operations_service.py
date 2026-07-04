import json
import logging
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc, extract, func
import models
from services.filing_readiness_service import compute_filing_readiness
from services.risk_scoring_service import compute_risk_score

logger = logging.getLogger(__name__)


def create_filing_package(db: Session, org_id: str, month: str, created_by: str) -> dict:
    readiness = compute_filing_readiness(db, org_id, month)
    risk = compute_risk_score(db, org_id, month)

    anomalies = db.query(models.Anomaly).filter(
        models.Anomaly.org_id == org_id,
        extract("year", models.Anomaly.created_at) == int(month.split("-")[0]),
        extract("month", models.Anomaly.created_at) == int(month.split("-")[1]),
    ).all()

    sales = db.query(func.sum(models.Transaction.total_amount)).filter(
        models.Transaction.org_id == org_id,
        models.Transaction.transaction_type == models.TransactionType.SALE,
        extract("year", models.Transaction.date) == int(month.split("-")[0]),
        extract("month", models.Transaction.date) == int(month.split("-")[1]),
    ).scalar() or 0

    itc = db.query(func.sum(models.Transaction.gst_amount)).filter(
        models.Transaction.org_id == org_id,
        models.Transaction.transaction_type == models.TransactionType.EXPENSE,
        extract("year", models.Transaction.date) == int(month.split("-")[0]),
        extract("month", models.Transaction.date) == int(month.split("-")[1]),
    ).scalar() or 0

    sections = {
        "sales_summary": {"total": round(sales, 2)},
        "itc_summary": {"eligible": round(itc, 2)},
        "risk_score": risk.get("overall_score", 0),
        "filing_readiness": readiness.get("overall_score", 0),
    }

    validation = _validate_package(anomalies, readiness)

    package = models.FilingPackage(
        org_id=org_id,
        month=month,
        status=models.FilingPackageStatus.DRAFT,
        sections=sections,
        validation=validation,
        created_by=created_by,
    )
    db.add(package)
    db.commit()
    db.refresh(package)

    return _package_to_dict(package)


def submit_for_approval(db: Session, package_id: str, org_id: str) -> dict:
    package = db.query(models.FilingPackage).filter(
        models.FilingPackage.id == package_id,
        models.FilingPackage.org_id == org_id,
    ).first()
    if not package:
        raise ValueError("Package not found")

    package.status = models.FilingPackageStatus.IN_REVIEW
    db.commit()

    return _package_to_dict(package)


def approve_package(
    db: Session, package_id: str, org_id: str,
    user_id: str, approve: bool, comments: Optional[str] = None,
) -> dict:
    package = db.query(models.FilingPackage).filter(
        models.FilingPackage.id == package_id,
        models.FilingPackage.org_id == org_id,
    ).first()
    if not package:
        raise ValueError("Package not found")

    status = models.ApprovalStatus.APPROVED if approve else models.ApprovalStatus.REJECTED

    approval = models.FilingApproval(
        package_id=package_id,
        user_id=user_id,
        status=status,
        comments=comments,
    )
    db.add(approval)

    if approve:
        package.status = models.FilingPackageStatus.APPROVED
        package.approved_by = user_id
    else:
        package.status = models.FilingPackageStatus.REJECTED

    db.commit()

    return _package_to_dict(package)


def get_package(db: Session, package_id: str, org_id: str) -> Optional[dict]:
    package = db.query(models.FilingPackage).filter(
        models.FilingPackage.id == package_id,
        models.FilingPackage.org_id == org_id,
    ).first()
    return _package_to_dict(package) if package else None


def list_packages(db: Session, org_id: str, limit: int = 20) -> list[dict]:
    packages = (
        db.query(models.FilingPackage)
        .filter(models.FilingPackage.org_id == org_id)
        .order_by(desc(models.FilingPackage.created_at))
        .limit(limit)
        .all()
    )
    return [_package_to_dict(p) for p in packages]


def export_package(db: Session, package_id: str, org_id: str, fmt: str = "json") -> str:
    package = get_package(db, package_id, org_id)
    if not package:
        raise ValueError("Package not found")

    if fmt == "json":
        return json.dumps(package, indent=2, default=str)
    elif fmt == "csv":
        lines = ["section,field,value"]
        sections = package.get("sections", {})
        for sec, fields in sections.items():
            if isinstance(fields, dict):
                for k, v in fields.items():
                    lines.append(f"{sec},{k},{v}")
            else:
                lines.append(f"{sec},{fields}")
        return "\n".join(lines)
    return json.dumps(package, indent=2, default=str)


def _validate_package(anomalies: list, readiness: dict) -> dict:
    unresolved_anomalies = [a for a in anomalies if not a.resolved]
    errors = []
    warnings = []

    if unresolved_anomalies:
        critical = [a for a in unresolved_anomalies if a.severity == models.AnomalySeverity.CRITICAL]
        if critical:
            errors.append(f"{len(critical)} critical anomalies unresolved")

    blockers = readiness.get("blockers", [])
    for b in blockers:
        if b.get("severity") in ("critical", "high"):
            errors.append(b.get("description"))

    if readiness.get("overall_score", 0) < 60:
        warnings.append(f"Filing readiness score is low ({readiness.get('overall_score')})")

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "anomaly_count": len(unresolved_anomalies),
    }


def _package_to_dict(p: models.FilingPackage) -> dict:
    approvals = []
    for a in p.approvals:
        approvals.append({
            "user_id": a.user_id,
            "status": a.status.value if a.status else "unknown",
            "comments": a.comments,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        })

    return {
        "id": p.id,
        "month": p.month,
        "status": p.status.value if p.status else "draft",
        "sections": p.sections,
        "validation": p.validation,
        "created_by": p.created_by,
        "approved_by": p.approved_by,
        "approvals": approvals,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "filed_at": p.filed_at.isoformat() if p.filed_at else None,
    }
