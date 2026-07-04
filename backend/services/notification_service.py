import logging
import smtplib
from email.mime.text import MIMEText
from typing import Optional
from sqlalchemy.orm import Session
import models

logger = logging.getLogger(__name__)


def get_or_create_config(db: Session, org_id: str) -> models.NotificationConfig:
    config = db.query(models.NotificationConfig).filter(
        models.NotificationConfig.org_id == org_id,
    ).first()
    if not config:
        config = models.NotificationConfig(org_id=org_id)
        db.add(config)
        db.commit()
        db.refresh(config)
    return config


def send_notification(
    db: Session, org_id: str,
    channel: str, recipient: str,
    subject: str, message: str,
    related_type: Optional[str] = None,
    related_id: Optional[str] = None,
) -> bool:
    log = models.NotificationLog(
        org_id=org_id,
        channel=channel,
        recipient=recipient,
        subject=subject,
        message=message,
        status="sent",
        related_type=related_type,
        related_id=related_id,
    )

    try:
        if channel == "email":
            _send_email(db, org_id, recipient, subject, message)
        elif channel == "log":
            logger.info("NOTIFICATION [%s] %s: %s", channel, recipient, subject)
        log.status = "sent"
    except Exception as e:
        logger.error("Failed to send %s notification: %s", channel, str(e))
        log.status = "failed"
        log.message = str(e)[:500]

    db.add(log)
    db.commit()
    return log.status == "sent"


def send_task_reminder(db: Session, task: dict, org_id: str) -> bool:
    config = get_or_create_config(db, org_id)
    if not config.email_enabled:
        logger.info("Email not enabled for org %s — skipping reminder", org_id)
        return False

    recipient = _get_user_email(db, task.get("assigned_to"))
    if not recipient:
        return False

    subject = f"Reminder: {task['title']}"
    message = (
        f"Task Reminder\n\n"
        f"Title: {task['title']}\n"
        f"Priority: {task.get('priority', 'medium')}\n"
        f"Due: {task.get('due_date', 'No deadline')}\n"
        f"Status: {task.get('status', 'open')}\n\n"
        f"Please complete this task in ComplianceOS."
    )
    return send_notification(db, org_id, "email", recipient, subject, message,
                             "task", task.get("id"))


def send_sla_alert(db: Session, workflow: dict, org_id: str) -> bool:
    config = get_or_create_config(db, org_id)
    if not config.email_enabled:
        return False

    recipient = _get_user_email(db, workflow.get("assigned_to"))
    if not recipient:
        return False

    subject = f"SLA BREACH: {workflow.get('workflow_type', 'Workflow')} overdue"
    message = (
        f"SLA Breach Alert\n\n"
        f"Workflow: {workflow.get('workflow_type')}\n"
        f"State: {workflow.get('current_state')}\n"
        f"Deadline was: {workflow.get('sla_deadline')}\n"
        f"Escalated: Yes\n\n"
        f"Immediate attention required in ComplianceOS."
    )
    return send_notification(db, org_id, "email", recipient, subject, message,
                             "workflow", workflow.get("id"))


def _send_email(db: Session, org_id: str, to: str, subject: str, body: str):
    config = get_or_create_config(db, org_id)
    if not config.smtp_host or not config.smtp_user:
        logger.warning("SMTP not configured for org %s", org_id)
        return

    msg = MIMEText(body, "plain")
    msg["Subject"] = subject
    msg["From"] = config.smtp_from or config.smtp_user
    msg["To"] = to

    with smtplib.SMTP(config.smtp_host, config.smtp_port) as server:
        server.starttls()
        server.login(config.smtp_user, config.smtp_password)
        server.send_message(msg)


def _get_user_email(db: Session, user_id: Optional[str]) -> Optional[str]:
    if not user_id:
        return None
    user = db.query(models.User).filter(models.User.id == user_id).first()
    return user.email if user else None


def log_notification(db: Session, org_id: str, channel: str, recipient: str,
                     subject: str, related_type: str = None, related_id: str = None):
    log = models.NotificationLog(
        org_id=org_id,
        channel=channel,
        recipient=recipient,
        subject=subject,
        status="logged",
        related_type=related_type,
        related_id=related_id,
    )
    db.add(log)
    db.commit()
