import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from database import get_db
import models
import auth
from services.filing_operations_service import (
    create_filing_package, submit_for_approval, approve_package,
    get_package, list_packages, export_package,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/filing", tags=["filing"])


class ApproveRequest(BaseModel):
    approve: bool
    comments: Optional[str] = None


@router.get("/packages")
def get_packages(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return list_packages(db, current_user.org_id)


@router.post("/packages")
def create_package(
    month: str = Query(..., description="Month in YYYY-MM format"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return create_filing_package(db, current_user.org_id, month, current_user.id)


@router.get("/packages/{package_id}")
def get_package_detail(
    package_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    result = get_package(db, package_id, current_user.org_id)
    if not result:
        raise HTTPException(status_code=404, detail="Package not found")
    return result


@router.post("/packages/{package_id}/submit")
def submit_package(
    package_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    try:
        return submit_for_approval(db, package_id, current_user.org_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/packages/{package_id}/approve")
def approve_package_endpoint(
    package_id: str, req: ApproveRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    try:
        return approve_package(db, package_id, current_user.org_id, current_user.id,
                               req.approve, req.comments)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/packages/{package_id}/export")
def export_package_endpoint(
    package_id: str,
    format: str = Query("json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    try:
        content = export_package(db, package_id, current_user.org_id, format)
        media = "application/json" if format == "json" else "text/csv"
        return Response(content=content, media_type=media,
                        headers={"Content-Disposition": f"attachment; filename=filing_{package_id}.{format}"})
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
