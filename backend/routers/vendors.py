import logging
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List

from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.vendor_intelligence_service import (
    compute_vendor_profiles,
    get_top_vendors,
    get_risky_vendors,
    get_vendor_trend,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.get("/")
def list_vendors(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("vendors:read")),
):
    return compute_vendor_profiles(db, principal.org_id)


@router.get("/top")
def top_vendors(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("vendors:read")),
):
    return get_top_vendors(db, principal.org_id, limit)


@router.get("/risky")
def risky_vendors(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("vendors:read")),
):
    return get_risky_vendors(db, principal.org_id, limit)


@router.get("/{vendor_name}/trend")
def vendor_trend(
    vendor_name: str,
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("vendors:read")),
):
    return get_vendor_trend(db, principal.org_id, vendor_name, months)
