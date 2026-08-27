import config
from celery import Celery

celery_app = Celery(
    "compliance_os",
    broker=config.REDIS_URL or "redis://localhost:6379/0",
    backend=config.REDIS_URL or "redis://localhost:6379/0",
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

celery_app.autodiscover_tasks(["tasks"])
