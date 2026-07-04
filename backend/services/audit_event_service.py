import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import models

logger = logging.getLogger(__name__)


def record_event(
    db: Session, org_id: str,
    event_type: str, source_type: str, source_id: str,
    action: str, actor_id: Optional[str] = None,
    before_state: Optional[dict] = None,
    after_state: Optional[dict] = None,
    context_data: Optional[dict] = None,
) -> dict:
    raw = json.dumps({
        "org_id": org_id, "event_type": event_type, "source_id": source_id,
        "action": action, "created_at": datetime.now(timezone.utc).isoformat(),
    }, sort_keys=True, default=str)
    immutable_hash = hashlib.sha256(raw.encode()).hexdigest()

    event = models.AuditEvent(
        org_id=org_id,
        event_type=event_type,
        source_type=source_type,
        source_id=source_id,
        actor_id=actor_id,
        action=action,
        before_state=before_state,
        after_state=after_state,
        context_data=context_data,
        immutable_hash=immutable_hash,
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    return _event_to_dict(event)


def verify_event(event: models.AuditEvent) -> bool:
    raw = json.dumps({
        "org_id": event.org_id, "event_type": event.event_type,
        "source_id": event.source_id, "action": event.action,
        "created_at": event.created_at.isoformat() if event.created_at else "",
    }, sort_keys=True, default=str)
    expected_hash = hashlib.sha256(raw.encode()).hexdigest()
    return event.immutable_hash == expected_hash


def search_events(
    db: Session, org_id: str,
    event_type: Optional[str] = None,
    source_type: Optional[str] = None,
    source_id: Optional[str] = None,
    actor_id: Optional[str] = None,
    action: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    q = db.query(models.AuditEvent).filter(models.AuditEvent.org_id == org_id)

    if event_type:
        q = q.filter(models.AuditEvent.event_type == event_type)
    if source_type:
        q = q.filter(models.AuditEvent.source_type == source_type)
    if source_id:
        q = q.filter(models.AuditEvent.source_id == source_id)
    if actor_id:
        q = q.filter(models.AuditEvent.actor_id == actor_id)
    if action:
        q = q.filter(models.AuditEvent.action == action)

    events = q.order_by(desc(models.AuditEvent.created_at)).limit(limit).all()

    result = []
    for e in events:
        d = _event_to_dict(e)
        d["tampered"] = not verify_event(e)
        result.append(d)

    return result


def export_events(
    db: Session, org_id: str,
    event_type: Optional[str] = None,
    source_type: Optional[str] = None,
    limit: int = 100,
    fmt: str = "json",
) -> str:
    events = search_events(db, org_id, event_type=event_type, source_type=source_type, limit=limit)

    if fmt == "json":
        return json.dumps(events, indent=2, default=str)
    elif fmt == "csv":
        if not events:
            return "event_type,source_type,source_id,action,actor_id,created_at,tampered"
        lines = ["event_type,source_type,source_id,action,actor_id,created_at,tampered"]
        for e in events:
            lines.append(
                f"{e.get('event_type','')},{e.get('source_type','')},{e.get('source_id','')},"
                f"{e.get('action','')},{e.get('actor_id','')},{e.get('created_at','')},{e.get('tampered','')}"
            )
        return "\n".join(lines)
    return json.dumps(events, indent=2, default=str)


def _event_to_dict(e: models.AuditEvent) -> dict:
    return {
        "id": e.id,
        "event_type": e.event_type,
        "source_type": e.source_type,
        "source_id": e.source_id,
        "actor_id": e.actor_id,
        "action": e.action,
        "before_state": e.before_state,
        "after_state": e.after_state,
        "context_data": e.context_data,
        "immutable_hash": e.immutable_hash,
        "created_at": e.created_at.isoformat() if e.created_at else None,
    }
