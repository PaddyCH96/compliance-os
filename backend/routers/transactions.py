import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional

from database import get_db
import models
import schemas
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.summary_generator import generate_monthly_summary, export_gstr_data

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("/", response_model=List[schemas.TransactionResponse])
def get_transactions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    month: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("transactions:read")),
):
    q = db.query(models.Transaction).filter(models.Transaction.org_id == principal.org_id)
    if month:
        try:
            y, m = month.split("-")
            from sqlalchemy import extract
            q = q.filter(extract("year", models.Transaction.date) == int(y))
            q = q.filter(extract("month", models.Transaction.date) == int(m))
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="Invalid month format. Use YYYY-MM")
    return q.order_by(desc(models.Transaction.date)).offset(skip).limit(limit).all()


@router.get("/summary", response_model=schemas.SummaryResponse)
def get_summary(
    month: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("transactions:read")),
):
    return generate_monthly_summary(db, principal.org_id, month)


@router.get("/export")
def export_summary(
    month: str,
    format: str = "json",
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("transactions:read")),
):
    if format not in ("json", "csv"):
        raise HTTPException(status_code=400, detail=f"Unsupported export format: {format}")

    summary = generate_monthly_summary(db, principal.org_id, month)
    content = export_gstr_data(summary, format)

    media_type = "application/json" if format == "json" else "text/csv"
    filename = f"GSTR_Export_{month}.{format}"

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
