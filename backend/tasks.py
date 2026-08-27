import logging
from celery_app import celery_app
from celery.schedules import crontab

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_document_task(self, job_id: str):
    try:
        from job_processor import process_document
        process_document(job_id)
    except Exception as exc:
        logger.error("Task failed for job %s: %s", job_id, exc)
        self.retry(exc=exc)


@celery_app.task
def archive_audit_logs_task():
    from database import SessionLocal
    from services.archival_service import archive_old_audit_events
    db = SessionLocal()
    try:
        return archive_old_audit_events(db)
    finally:
        db.close()


celery_app.conf.beat_schedule = {
    "archive-audit-logs-daily": {
        "task": "tasks.archive_audit_logs_task",
        "schedule": crontab(hour=2, minute=0),
    },
}
