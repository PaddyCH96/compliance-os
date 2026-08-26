import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List

from database import get_db
import models
import schemas
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/", response_model=List[schemas.DocumentListResponse])
def get_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("documents:read")),
):
    tx_count_subq = (
        db.query(
            models.Transaction.document_id,
            func.count(models.Transaction.id).label("cnt")
        )
        .filter(models.Transaction.org_id == principal.org_id)
        .group_by(models.Transaction.document_id)
        .subquery()
    )
    docs = (
        db.query(models.Document, tx_count_subq.c.cnt)
        .outerjoin(tx_count_subq, models.Document.id == tx_count_subq.c.document_id)
        .filter(models.Document.org_id == principal.org_id)
        .order_by(desc(models.Document.uploaded_at))
        .offset(skip)
        .limit(limit)
        .all()
    )
    result = []
    for doc, tx_count in docs:
        result.append(schemas.DocumentListResponse(
            id=doc.id,
            filename=doc.filename,
            status=doc.status.value if doc.status else "UNKNOWN",
            file_type=doc.file_type,
            file_size=doc.file_size,
            uploaded_at=doc.uploaded_at,
            transaction_count=tx_count or 0,
        ))
    return result


@router.get("/{doc_id}", response_model=schemas.DocumentResponse)
def get_document(
    doc_id: str,
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("documents:read")),
):
    doc = db.query(models.Document).filter(
        models.Document.id == doc_id,
        models.Document.org_id == principal.org_id,
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc
