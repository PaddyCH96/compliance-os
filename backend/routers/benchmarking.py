import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
import models
import auth
from services.benchmarking_service import (
    compute_benchmarks, get_benchmarks, get_org_benchmark_comparison,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/benchmarking", tags=["benchmarking"])


@router.post("/compute")
def compute(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if current_user.role not in (models.UserRole.ADMIN,):
        raise HTTPException(status_code=403, detail="Only admins can compute benchmarks")
    return compute_benchmarks(db)


@router.get("/")
def list_benchmarks(
    benchmark_type: str = Query("risk_score", description="Benchmark type"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_benchmarks(db, benchmark_type)


@router.get("/compare")
def compare(
    benchmark_type: str = Query("risk_score", description="Benchmark type"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return get_org_benchmark_comparison(db, current_user.org_id, benchmark_type)
