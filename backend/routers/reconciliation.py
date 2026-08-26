import logging

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List

from database import get_db
import models
import schemas
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.reconciliation_service import parse_bank_csv, match_transactions, compute_reconciliation_score
from services.audit_service import log_action

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reconciliation", tags=["reconciliation"])


@router.post("/upload")
def upload_statement(
    file: UploadFile = File(...),
    month: str = "",
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("reconciliation:write")),
):
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    content = file.file.read().decode("utf-8", errors="ignore")
    rows = parse_bank_csv(content)
    if not rows:
        raise HTTPException(status_code=400, detail="No valid rows found in CSV")

    total_deposits = sum(r["deposit"] for r in rows)
    total_withdrawals = sum(r["withdrawal"] for r in rows)

    statement = models.BankStatement(
        org_id=principal.org_id,
        filename=file.filename,
        statement_month=month or None,
        uploaded_by=principal.user_id if isinstance(principal, UserPrincipal) else None,
        total_deposits=total_deposits,
        total_withdrawals=total_withdrawals,
    )
    db.add(statement)
    db.flush()

    matched, unmatched = match_transactions(db, principal.org_id, rows)

    for bt in matched:
        bt.statement_id = statement.id
        db.add(bt)
    for bt in unmatched:
        bt.statement_id = statement.id
        db.add(bt)

    db.flush()

    score = compute_reconciliation_score(len(matched), len(rows))
    result = models.ReconciliationResult(
        org_id=principal.org_id,
        statement_id=statement.id,
        total_matched=len(matched),
        total_unmatched=len(unmatched),
        reconciliation_score=score,
    )
    db.add(result)
    db.commit()

    log_action(db, principal.org_id, principal.user_id if isinstance(principal, UserPrincipal) else None,
               "reconciliation.uploaded", "bank_statement", statement.id,
               {"rows": len(rows), "matched": len(matched), "score": score})

    return {
        "id": statement.id,
        "filename": file.filename,
        "total_transactions": len(rows),
        "total_deposits": total_deposits,
        "total_withdrawals": total_withdrawals,
        "matched": len(matched),
        "unmatched": len(unmatched),
        "reconciliation_score": score,
    }


@router.get("/", response_model=List[schemas.ReconciliationDetailResponse])
def list_reconciliations(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("reconciliation:read")),
):
    results = (
        db.query(models.ReconciliationResult)
        .filter(models.ReconciliationResult.org_id == principal.org_id)
        .order_by(desc(models.ReconciliationResult.created_at))
        .all()
    )
    output = []
    for r in results:
        stmt = r.statement
        output.append(schemas.ReconciliationDetailResponse(
            id=r.id,
            filename=stmt.filename if stmt else "Unknown",
            statement_month=stmt.statement_month if stmt else None,
            total_matched=r.total_matched,
            total_unmatched=r.total_unmatched,
            reconciliation_score=r.reconciliation_score,
            created_at=r.created_at,
        ))
    return output


@router.get("/{result_id}")
def get_reconciliation(
    result_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("reconciliation:read")),
):
    result = db.query(models.ReconciliationResult).filter(
        models.ReconciliationResult.id == result_id,
        models.ReconciliationResult.org_id == principal.org_id,
    ).first()
    if not result:
        raise HTTPException(status_code=404, detail="Reconciliation not found")

    stmt = result.statement
    bank_txns = db.query(models.BankTransaction).filter(
        models.BankTransaction.statement_id == stmt.id
    ).all() if stmt else []

    return {
        "id": result.id,
        "filename": stmt.filename if stmt else "Unknown",
        "statement_month": stmt.statement_month if stmt else None,
        "total_matched": result.total_matched,
        "total_unmatched": result.total_unmatched,
        "reconciliation_score": result.reconciliation_score,
        "created_at": result.created_at,
        "transactions": [
            {
                "date": bt.date,
                "description": bt.description,
                "withdrawal": bt.withdrawal,
                "deposit": bt.deposit,
                "matched": bt.matched_transaction_id is not None,
            }
            for bt in bank_txns
        ],
    }
