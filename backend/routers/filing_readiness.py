import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.filing_readiness_service import compute_filing_readiness

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/filing-readiness", tags=["filing-readiness"])


@router.get("/")
def get_filing_readiness(
    month: str = Query(..., description="Month in YYYY-MM format"),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("filing:read")),
):
    result = compute_filing_readiness(db, principal.org_id, month)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
