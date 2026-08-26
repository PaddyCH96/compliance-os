import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.copilot_service import answer_query, get_suggestions

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/copilot", tags=["copilot"])


class AskRequest(BaseModel):
    query: str


@router.post("/ask")
def ask_copilot(
    req: AskRequest,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("copilot:read")),
):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    return answer_query(db, principal.org_id, principal.user_id if isinstance(principal, UserPrincipal) else None, req.query)


@router.get("/suggestions")
def copilot_suggestions(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("copilot:read")),
):
    return {"suggestions": get_suggestions(db, principal.org_id)}
