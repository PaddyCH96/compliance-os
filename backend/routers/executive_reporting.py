import logging
from fastapi import APIRouter, Depends, Query
from typing import Optional
from sqlalchemy.orm import Session

from database import get_db
import models
import auth
from services.executive_reporting_service import (
    get_compliance_posture, get_risk_trends, get_filing_readiness_trend,
    get_unresolved_issues, get_team_workload, get_volume_metrics,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/posture")
def compliance_posture(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_compliance_posture(db, current_user.org_id)


@router.get("/risk-trend")
def risk_trend(
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_risk_trends(db, current_user.org_id, months)


@router.get("/filing-trend")
def filing_trend(
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_filing_readiness_trend(db, current_user.org_id, months)


@router.get("/issues")
def unresolved_issues(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_unresolved_issues(db, current_user.org_id)


@router.get("/workload")
def team_workload(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_team_workload(db, current_user.org_id)


@router.get("/metrics")
def volume_metrics(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_volume_metrics(db, current_user.org_id)
