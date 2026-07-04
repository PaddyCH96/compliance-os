import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from database import get_db
import models
import auth
from services.copilot_service import answer_query, get_suggestions

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/copilot", tags=["copilot"])


class AskRequest(BaseModel):
    query: str


@router.post("/ask")
def ask_copilot(
    req: AskRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    return answer_query(db, current_user.org_id, current_user.id, req.query)


@router.get("/suggestions")
def copilot_suggestions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return {"suggestions": get_suggestions(db, current_user.org_id)}
