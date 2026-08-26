import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.erp_integration_service import (
    create_sync_config, update_sync_config, sync_now,
    get_sync_history, list_configs, ERP_TYPES,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations", tags=["integrations"])


class CreateConfigRequest(BaseModel):
    erp_type: str
    config: dict
    sync_options: Optional[dict] = None


class UpdateConfigRequest(BaseModel):
    config: Optional[dict] = None
    sync_options: Optional[dict] = None
    enabled: Optional[bool] = None


@router.get("/")
def list_integrations(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("erp_integrations:read")),
):
    return list_configs(db, principal.org_id)


@router.post("/")
def create_integration(
    req: CreateConfigRequest,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("erp_integrations:write")),
):
    if req.erp_type not in ERP_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported ERP type. Supported: {ERP_TYPES}")
    return create_sync_config(db, principal.org_id, req.erp_type, req.config, req.sync_options)


@router.put("/{config_id}")
def update_integration(
    config_id: str, req: UpdateConfigRequest,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("erp_integrations:write")),
):
    try:
        return update_sync_config(db, config_id, principal.org_id, req.model_dump(exclude_none=True))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{config_id}/sync")
def trigger_sync(
    config_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("erp_integrations:write")),
):
    try:
        return sync_now(db, config_id, principal.org_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{config_id}/history")
def sync_history(
    config_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("erp_integrations:read")),
):
    return get_sync_history(db, config_id, principal.org_id)
