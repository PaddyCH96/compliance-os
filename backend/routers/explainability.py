import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db
import models
import auth
from services.explainability_service import (
    explain_risk_score,
    explain_reconciliation,
    explain_transaction,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/explain", tags=["explain"])


@router.get("/score")
def get_score_explanation(
    month: str = Query(..., description="Month in YYYY-MM format"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    result = explain_risk_score(db, current_user.org_id, month)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/reconciliation/{statement_id}")
def get_reconciliation_explanation(
    statement_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    result = explain_reconciliation(db, current_user.org_id, statement_id)
    if not result:
        raise HTTPException(status_code=404, detail="Statement not found")
    return result


@router.get("/transaction/{transaction_id}")
def get_transaction_explanation(
    transaction_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    result = explain_transaction(db, transaction_id)
    if not result:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return result
