import logging
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from sqlalchemy.orm import Session
from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.rules_engine_service import (
    create_rule, update_rule, list_rules, delete_rule,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/custom-rules", tags=["custom-rules"])


@router.post("/")
def create_rule_endpoint(
    name: str,
    rule_type: str,
    conditions: dict,
    actions: Optional[dict] = None,
    severity: str = "medium",
    priority: int = 100,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("custom_rules:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN", "ACCOUNTANT"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return create_rule(
        db, principal.org_id, name, rule_type, conditions,
        actions=actions, severity=severity, priority=priority,
        created_by=principal.user_id if isinstance(principal, UserPrincipal) else None,
    )


@router.get("/")
def list_rules_endpoint(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("custom_rules:read")),
):
    return list_rules(db, principal.org_id)


@router.put("/{rule_id}")
def update_rule_endpoint(
    rule_id: str,
    updates: dict,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("custom_rules:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN", "ACCOUNTANT"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    try:
        return update_rule(db, rule_id, principal.org_id, updates, user_id=principal.user_id if isinstance(principal, UserPrincipal) else None)
    except ValueError:
        raise HTTPException(status_code=404, detail="Rule not found")


@router.delete("/{rule_id}")
def delete_rule_endpoint(
    rule_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("custom_rules:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can delete rules")
    if delete_rule(db, rule_id, principal.org_id):
        return {"status": "deleted"}
    raise HTTPException(status_code=404, detail="Rule not found")
