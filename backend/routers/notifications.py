import logging
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.notification_service import get_or_create_config, send_notification

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notifications", tags=["notifications"])


class UpdateConfigRequest(BaseModel):
    email_enabled: Optional[bool] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from: Optional[str] = None
    slack_webhook: Optional[str] = None
    reminder_days_before: Optional[int] = None


@router.get("/config")
def get_config(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("notifications:read")),
):
    config = get_or_create_config(db, principal.org_id)
    return {
        "email_enabled": config.email_enabled,
        "smtp_host": config.smtp_host,
        "smtp_port": config.smtp_port,
        "smtp_from": config.smtp_from,
        "slack_webhook": config.slack_webhook,
        "reminder_days_before": config.reminder_days_before,
    }


@router.put("/config")
def update_config(
    req: UpdateConfigRequest,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("notifications:write")),
):
    config = get_or_create_config(db, principal.org_id)
    update_data = req.model_dump(exclude_none=True)
    for key, value in update_data.items():
        setattr(config, key, value)
    db.commit()
    return {"message": "Notification config updated"}
