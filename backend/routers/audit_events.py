import logging
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from typing import Optional
from sqlalchemy.orm import Session

from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.audit_event_service import search_events, export_events, record_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/events")
def get_events(
    event_type: Optional[str] = None,
    source_type: Optional[str] = None,
    source_id: Optional[str] = None,
    action: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("audit_events:read")),
):
    return search_events(
        db, principal.org_id,
        event_type=event_type, source_type=source_type,
        source_id=source_id, action=action, limit=limit,
    )


@router.get("/events/export")
def export_events_endpoint(
    event_type: Optional[str] = None,
    source_type: Optional[str] = None,
    format: str = Query("json", pattern="^(json|csv)$"),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("audit_events:read")),
):
    content = export_events(db, principal.org_id, event_type, source_type, limit, format)
    media = "application/json" if format == "json" else "text/csv"
    return Response(
        content=content,
        media_type=media,
        headers={"Content-Disposition": f"attachment; filename=audit_events.{format}"},
    )
