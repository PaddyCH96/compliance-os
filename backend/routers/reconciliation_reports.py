import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.reconciliation_intelligence_service import (
    generate_reconciliation_report,
    get_reconciliation_gaps,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reconciliation", tags=["reconciliation"])


@router.get("/reports")
def list_reports(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("reconciliation:read")),
):
    statements = (
        db.query(models.BankStatement)
        .filter(models.BankStatement.org_id == principal.org_id)
        .order_by(models.BankStatement.uploaded_at.desc())
        .all()
    )
    reports = []
    for stmt in statements:
        result = db.query(models.ReconciliationResult).filter(
            models.ReconciliationResult.statement_id == stmt.id,
        ).first()
        reports.append({
            "statement_id": stmt.id,
            "filename": stmt.filename,
            "statement_month": stmt.statement_month,
            "total_transactions": stmt.total_deposits + stmt.total_withdrawals,
            "reconciliation_score": result.reconciliation_score if result else 0,
            "uploaded_at": stmt.uploaded_at.isoformat() if stmt.uploaded_at else None,
        })
    return reports


@router.get("/reports/{statement_id}")
def get_report(
    statement_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("reconciliation:read")),
):
    report = generate_reconciliation_report(db, principal.org_id, statement_id)
    if not report:
        raise HTTPException(status_code=404, detail="Statement not found")
    return report


@router.get("/gaps")
def reconciliation_gaps(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("reconciliation:read")),
):
    return get_reconciliation_gaps(db, principal.org_id)
