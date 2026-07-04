import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db
import models
import auth
from services.risk_scoring_service import compute_risk_score, get_risk_trend

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/risk", tags=["risk"])


@router.get("/score")
def get_risk_score(
    month: str = Query(..., description="Month in YYYY-MM format"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    result = compute_risk_score(db, current_user.org_id, month)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/trend")
def risk_trend(
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_risk_trend(db, current_user.org_id, months)


@router.get("/dimensions")
def risk_dimensions(
    month: str = Query(..., description="Month in YYYY-MM format"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    result = compute_risk_score(db, current_user.org_id, month)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return {
        "overall_score": result["overall_score"],
        "label": result["label"],
        "dimensions": result["dimensions"],
        "improvement_actions": result.get("improvement_actions", []),
    }
