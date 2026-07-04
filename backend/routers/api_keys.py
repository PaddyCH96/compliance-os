import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
import models
import auth
from services.api_platform_service import (
    generate_api_key as create_api_key, list_api_keys, revoke_api_key,
    get_usage_stats,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api-keys", tags=["api-keys"])


@router.post("/")
def create_key(
    name: str,
    scopes: str = "read",
    rate_limit: int = 60,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if current_user.role not in (models.UserRole.ADMIN,):
        raise HTTPException(status_code=403, detail="Only admins can manage API keys")
    return create_api_key(
        db, current_user.org_id, name,
        scopes=scopes.split(","),
        rate_limit=rate_limit,
    )


@router.get("/")
def list_keys(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if current_user.role not in (models.UserRole.ADMIN, models.UserRole.ACCOUNTANT):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return list_api_keys(db, current_user.org_id)


@router.delete("/{key_id}")
def revoke_key(
    key_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if current_user.role not in (models.UserRole.ADMIN,):
        raise HTTPException(status_code=403, detail="Only admins can revoke API keys")
    if revoke_api_key(db, key_id, current_user.org_id):
        return {"status": "revoked"}
    raise HTTPException(status_code=404, detail="API key not found")


@router.get("/usage")
def usage_stats(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_usage_stats(db, current_user.org_id)
