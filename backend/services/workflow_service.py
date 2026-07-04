import hashlib
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
import models

logger = logging.getLogger(__name__)


def create_workflow(
    db: Session, org_id: str, workflow_type: models.WorkflowType,
    entity_type: Optional[str] = None, entity_id: Optional[str] = None,
    priority: models.TaskPriority = models.TaskPriority.MEDIUM,
    assigned_to: Optional[str] = None,
    context_data: Optional[dict] = None,
) -> dict:
    definition = db.query(models.WorkflowDefinition).filter(
        models.WorkflowDefinition.org_id == org_id,
        models.WorkflowDefinition.workflow_type == workflow_type,
        models.WorkflowDefinition.active == True,
    ).first()

    sla_hours = definition.sla_hours if definition else 48
    sla_deadline = datetime.now(timezone.utc) + timedelta(hours=sla_hours)

    instance = models.WorkflowInstance(
        org_id=org_id,
        workflow_type=workflow_type,
        current_state=models.WorkflowState.NEW,
        entity_type=entity_type,
        entity_id=entity_id,
        assigned_to=assigned_to,
        priority=priority,
        sla_deadline=sla_deadline,
        context_data=context_data or {},
        is_open=True,
    )
    db.add(instance)
    db.commit()
    db.refresh(instance)

    _create_audit_event(db, org_id, "workflow.created", "workflow", instance.id,
                        None, {"state": "NEW", "workflow_type": workflow_type.value})

    task_title = _generate_task_title(workflow_type, context_data)
    task = models.Task(
        org_id=org_id,
        workflow_id=instance.id,
        title=task_title,
        assigned_to=assigned_to,
        priority=priority,
        due_date=sla_deadline,
        status=models.TaskStatus.OPEN,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    return _workflow_to_dict(instance)


def transition_workflow(
    db: Session, workflow_id: str, org_id: str,
    new_state: models.WorkflowState, actor_id: Optional[str] = None,
    comment: Optional[str] = None,
) -> dict:
    instance = db.query(models.WorkflowInstance).filter(
        models.WorkflowInstance.id == workflow_id,
        models.WorkflowInstance.org_id == org_id,
    ).first()
    if not instance:
        raise ValueError("Workflow not found")

    old_state = instance.current_state
    instance.current_state = new_state

    if new_state in (models.WorkflowState.RESOLVED, models.WorkflowState.CLOSED):
        instance.is_open = False
        instance.completed_at = datetime.now(timezone.utc)

    db.commit()

    _create_audit_event(db, org_id, "workflow.transitioned", "workflow", workflow_id,
                        {"state": old_state.value}, {"state": new_state.value, "comment": comment},
                        actor_id=actor_id)

    return _workflow_to_dict(instance)


def assign_workflow(db: Session, workflow_id: str, org_id: str, user_id: str) -> dict:
    instance = db.query(models.WorkflowInstance).filter(
        models.WorkflowInstance.id == workflow_id,
        models.WorkflowInstance.org_id == org_id,
    ).first()
    if not instance:
        raise ValueError("Workflow not found")

    old_assignee = instance.assigned_to
    instance.assigned_to = user_id
    db.commit()

    _create_audit_event(db, org_id, "workflow.assigned", "workflow", workflow_id,
                        {"assigned_to": old_assignee}, {"assigned_to": user_id})

    return _workflow_to_dict(instance)


def check_sla_breaches(db: Session, org_id: str) -> list[dict]:
    now = datetime.now(timezone.utc)
    breached = db.query(models.WorkflowInstance).filter(
        models.WorkflowInstance.org_id == org_id,
        models.WorkflowInstance.is_open == True,
        models.WorkflowInstance.sla_deadline < now,
        models.WorkflowInstance.escalated == False,
    ).all()

    results = []
    for wf in breached:
        wf.escalated = True
        db.commit()
        _create_audit_event(db, org_id, "workflow.sla_breached", "workflow", wf.id,
                            None, {"sla_deadline": wf.sla_deadline.isoformat()})
        results.append(_workflow_to_dict(wf))

    return results


def list_workflows(
    db: Session, org_id: str,
    workflow_type: Optional[str] = None,
    is_open: Optional[bool] = None,
    limit: int = 50,
) -> list[dict]:
    q = db.query(models.WorkflowInstance).filter(
        models.WorkflowInstance.org_id == org_id,
    )
    if workflow_type:
        q = q.filter(models.WorkflowInstance.workflow_type == workflow_type)
    if is_open is not None:
        q = q.filter(models.WorkflowInstance.is_open == is_open)

    return [_workflow_to_dict(w) for w in q.order_by(desc(models.WorkflowInstance.created_at)).limit(limit).all()]


def list_tasks(
    db: Session, org_id: str,
    status: Optional[str] = None,
    assigned_to: Optional[str] = None,
    priority: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    q = db.query(models.Task).filter(models.Task.org_id == org_id)
    if status:
        q = q.filter(models.Task.status == status)
    if assigned_to:
        q = q.filter(models.Task.assigned_to == assigned_to)
    if priority:
        q = q.filter(models.Task.priority == priority)

    return [_task_to_dict(t) for t in q.order_by(desc(models.Task.created_at)).limit(limit).all()]


def complete_task(db: Session, task_id: str, org_id: str) -> dict:
    task = db.query(models.Task).filter(
        models.Task.id == task_id,
        models.Task.org_id == org_id,
    ).first()
    if not task:
        raise ValueError("Task not found")

    task.status = models.TaskStatus.DONE
    task.completed_at = datetime.now(timezone.utc)
    db.commit()

    _create_audit_event(db, org_id, "task.completed", "task", task_id,
                        None, {"status": "done"})

    return _task_to_dict(task)


def _generate_task_title(workflow_type: models.WorkflowType, context: Optional[dict]) -> str:
    titles = {
        models.WorkflowType.MISSING_INVOICE: "Upload missing invoice and verify with vendor",
        models.WorkflowType.GST_MISMATCH: "Resolve GST rate mismatch with vendor",
        models.WorkflowType.VENDOR_VERIFICATION: "Verify supplier GSTIN and documents",
        models.WorkflowType.FILING_READINESS: "Complete pre-filing checklist",
    }
    return titles.get(workflow_type, "Complete compliance task")


def _workflow_to_dict(wf: models.WorkflowInstance) -> dict:
    return {
        "id": wf.id,
        "workflow_type": wf.workflow_type.value if wf.workflow_type else None,
        "current_state": wf.current_state.value if wf.current_state else None,
        "entity_type": wf.entity_type,
        "entity_id": wf.entity_id,
        "assigned_to": wf.assigned_to,
        "priority": wf.priority.value if wf.priority else "medium",
        "sla_deadline": wf.sla_deadline.isoformat() if wf.sla_deadline else None,
        "escalated": wf.escalated,
        "is_open": wf.is_open,
        "created_at": wf.created_at.isoformat() if wf.created_at else None,
    }


def _task_to_dict(t: models.Task) -> dict:
    return {
        "id": t.id,
        "workflow_id": t.workflow_id,
        "title": t.title,
        "description": t.description,
        "assigned_to": t.assigned_to,
        "priority": t.priority.value if t.priority else "medium",
        "status": t.status.value if t.status else "open",
        "due_date": t.due_date.isoformat() if t.due_date else None,
        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        "created_at": t.created_at.isoformat() if t.created_at else None,
    }


def _create_audit_event(db, org_id, event_type, source_type, source_id,
                        before, after, actor_id=None):
    raw = json.dumps({
        "org_id": org_id, "event_type": event_type, "source_id": source_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }, sort_keys=True, default=str)
    immutable_hash = hashlib.sha256(raw.encode()).hexdigest()

    event = models.AuditEvent(
        org_id=org_id,
        event_type=event_type,
        source_type=source_type,
        source_id=source_id,
        actor_id=actor_id,
        action=event_type.split(".")[-1],
        before_state=before,
        after_state=after,
        immutable_hash=immutable_hash,
    )
    db.add(event)
    db.commit()
