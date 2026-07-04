import logging
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db
import models
import auth
from services.forecasting_service import compute_forecasts, get_forecast_history

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/forecasting", tags=["forecasting"])


@router.get("/")
def get_forecasts(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return compute_forecasts(db, current_user.org_id)


@router.get("/history")
def forecast_history(
    forecast_type: str = Query(..., description="gst_liability, revenue, expense, or cashflow_risk"),
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    valid_types = ["gst_liability", "revenue", "expense", "cashflow_risk"]
    if forecast_type not in valid_types:
        return {"error": f"Invalid type. Must be one of: {', '.join(valid_types)}"}
    return get_forecast_history(db, current_user.org_id, forecast_type, months)
