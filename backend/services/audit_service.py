import logging
from typing import Optional
from sqlalchemy.orm import Session
import models

logger = logging.getLogger(__name__)


def log_action(
    db: Session,
    org_id: str,
    user_id: Optional[str],
    action: str,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    details: Optional[dict] = None,
    ip_address: Optional[str] = None,
    request_id: Optional[str] = None,
):
    try:
        entry = models.AuditLog(
            org_id=org_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            ip_address=ip_address,
            request_id=request_id,
        )
        db.add(entry)
        db.commit()
    except Exception as e:
        logger.error("Failed to write audit log: %s", str(e))
        db.rollback()
