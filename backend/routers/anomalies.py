import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional

from database import get_db
import models
import schemas
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("/", response_model=List[schemas.AnomalyResponse])
def get_anomalies(
    severity: Optional[str] = None,
    resolved: Optional[bool] = None,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("anomalies:read")),
):
    q = db.query(models.Anomaly).filter(models.Anomaly.org_id == principal.org_id)
    if severity:
        q = q.filter(models.Anomaly.severity == severity)
    if resolved is not None:
        q = q.filter(models.Anomaly.resolved == resolved)
    return q.order_by(desc(models.Anomaly.created_at)).all()


@router.patch("/{anomaly_id}/resolve")
def resolve_anomaly(
    anomaly_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("anomalies:write")),
):
    from datetime import datetime, timezone
    anomaly = db.query(models.Anomaly).filter(
        models.Anomaly.id == anomaly_id,
        models.Anomaly.org_id == principal.org_id,
    ).first()
    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")
    anomaly.resolved = True
    anomaly.resolved_at = datetime.now(timezone.utc)
    anomaly.resolved_by = principal.user_id if isinstance(principal, UserPrincipal) else None
    db.commit()
    return {"message": "Anomaly resolved"}
