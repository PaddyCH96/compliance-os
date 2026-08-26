import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.workflow_service import (
    create_workflow, transition_workflow, assign_workflow,
    check_sla_breaches, list_workflows, list_tasks, complete_task,
)
from services.notification_service import send_sla_alert

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workflows", tags=["workflows"])


class CreateWorkflowRequest(BaseModel):
    workflow_type: str
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    priority: str = "medium"
    assigned_to: Optional[str] = None


class TransitionRequest(BaseModel):
    new_state: str
    comment: Optional[str] = None


class AssignRequest(BaseModel):
    user_id: str


@router.get("/")
def get_workflows(
    workflow_type: Optional[str] = None,
    is_open: Optional[bool] = None,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("workflows:read")),
):
    return list_workflows(db, principal.org_id, workflow_type, is_open)


@router.post("/")
def create_new_workflow(
    req: CreateWorkflowRequest,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("workflows:write")),
):
    try:
        wf_type = models.WorkflowType(req.workflow_type)
        priority = models.TaskPriority(req.priority)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid workflow type or priority")
    result = create_workflow(
        db, principal.org_id, wf_type,
        entity_type=req.entity_type, entity_id=req.entity_id,
        priority=priority, assigned_to=req.assigned_to,
    )
    return result


@router.post("/{workflow_id}/transition")
def transition(
    workflow_id: str, req: TransitionRequest,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("workflows:write")),
):
    try:
        new_state = models.WorkflowState(req.new_state)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid state")
    try:
        result = transition_workflow(db, workflow_id, principal.org_id, new_state, principal.user_id if isinstance(principal, UserPrincipal) else None)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{workflow_id}/assign")
def assign(
    workflow_id: str, req: AssignRequest,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("workflows:write")),
):
    try:
        return assign_workflow(db, workflow_id, principal.org_id, req.user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/check-sla")
def check_sla(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("workflows:write")),
):
    breached = check_sla_breaches(db, principal.org_id)
    for wf in breached:
        send_sla_alert(db, wf, principal.org_id)
    return {"breaches_found": len(breached), "breaches": breached}


@router.get("/tasks")
def get_tasks(
    status: Optional[str] = None,
    assigned_to: Optional[str] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("workflows:read")),
):
    return list_tasks(db, principal.org_id, status, assigned_to, priority)


@router.post("/tasks/{task_id}/complete")
def mark_task_done(
    task_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("workflows:write")),
):
    try:
        return complete_task(db, task_id, principal.org_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
