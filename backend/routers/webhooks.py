import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.api_platform_service import (
    create_webhook, list_webhooks, update_webhook,
    delete_webhook, get_webhook_history,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/")
def create_webhook_endpoint(
    url: str,
    events: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("webhooks:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can manage webhooks")
    result = create_webhook(
        db, principal.org_id, url,
        events=[e.strip() for e in events.split(",")],
    )
    return result


@router.get("/")
def list_webhooks_endpoint(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("webhooks:read")),
):
    return list_webhooks(db, principal.org_id)


@router.put("/{webhook_id}")
def update_webhook_endpoint(
    webhook_id: str,
    url: str = None,
    events: str = None,
    enabled: bool = None,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("webhooks:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can manage webhooks")
    updates = {}
    if url is not None:
        updates["url"] = url
    if events is not None:
        updates["events"] = [e.strip() for e in events.split(",")]
    if enabled is not None:
        updates["enabled"] = enabled
    result = update_webhook(db, webhook_id, principal.org_id, updates)
    if not result:
        raise HTTPException(status_code=404, detail="Webhook not found")
    return result


@router.delete("/{webhook_id}")
def delete_webhook_endpoint(
    webhook_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("webhooks:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can manage webhooks")
    if delete_webhook(db, webhook_id, principal.org_id):
        return {"status": "deleted"}
    raise HTTPException(status_code=404, detail="Webhook not found")


@router.get("/logs")
def webhook_logs(
    sub_id: str,
    limit: int = 20,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("webhooks:read")),
):
    return get_webhook_history(db, sub_id, principal.org_id, limit=limit)
