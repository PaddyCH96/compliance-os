import logging
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from sqlalchemy.orm import Session
from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.partner_portal_service import (
    register_partner, link_partner_user, add_client_relationship,
    list_client_orgs, get_partner_dashboard, get_partner_user_orgs,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/partner", tags=["partner"])


@router.post("/register")
def register_partner_endpoint(
    name: str,
    contact_email: str,
    contact_phone: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("partner_portal:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can register partners")
    return register_partner(db, name, contact_email, contact_phone)


@router.post("/users")
def link_partner_user_endpoint(
    partner_org_id: str,
    user_id: str,
    role: str = "viewer",
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("partner_portal:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can manage partner users")
    return link_partner_user(db, partner_org_id, user_id, role)


@router.post("/clients")
def add_client_relationship_endpoint(
    partner_org_id: str,
    client_org_id: str,
    access_level: str = "readonly",
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("partner_portal:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can manage client relationships")
    return add_client_relationship(db, partner_org_id, client_org_id, access_level)


@router.get("/clients")
def list_clients(
    partner_org_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("partner_portal:read")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can view client relationships")
    return list_client_orgs(db, partner_org_id)


@router.get("/dashboard")
def partner_dashboard(
    partner_org_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("partner_portal:read")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can view partner dashboard")
    return get_partner_dashboard(db, partner_org_id)
