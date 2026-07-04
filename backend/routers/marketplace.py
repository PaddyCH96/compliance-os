import logging
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from sqlalchemy.orm import Session
from database import get_db
import models
import auth
from services.marketplace_service import (
    list_available_apps, install_app, list_installed_apps, get_app_guide,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/marketplace", tags=["marketplace"])


@router.get("/apps")
def available_apps():
    return list_available_apps()


@router.get("/apps/{provider}/guide")
def app_guide(provider: str):
    guide = get_app_guide(provider)
    if not guide:
        raise HTTPException(status_code=404, detail="No guide available for this provider")
    return guide


@router.post("/install")
def install_app_endpoint(
    provider: str,
    config: dict,
    sync_options: Optional[dict] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if current_user.role not in (models.UserRole.ADMIN, models.UserRole.ACCOUNTANT):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    try:
        result = install_app(db, current_user.org_id, provider, config, sync_options)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/installed")
def installed_apps(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return list_installed_apps(db, current_user.org_id)
