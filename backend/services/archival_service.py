from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
import models

ARCHIVE_RETENTION_DAYS = 90


def archive_old_audit_events(db: Session) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=ARCHIVE_RETENTION_DAYS)
    old_events = db.query(models.AuditEvent).filter(
        models.AuditEvent.created_at < cutoff
    ).all()

    archived_count = 0
    for event in old_events:
        if hasattr(event, "archived_at"):
            event.archived_at = datetime.now(timezone.utc)
            archived_count += 1

    db.commit()
    return {"archived": archived_count, "cutoff": cutoff.isoformat()}
