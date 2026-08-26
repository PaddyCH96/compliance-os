import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
import models
from auth import get_current_principal, require_scope
from principal import ApiKeyPrincipal, UserPrincipal
from services.benchmarking_service import (
    compute_benchmarks, get_benchmarks, get_org_benchmark_comparison,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/benchmarking", tags=["benchmarking"])


@router.post("/compute")
def compute(
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("benchmarking:write")),
):
    if isinstance(principal, UserPrincipal) and principal.role not in ("ADMIN",):
        raise HTTPException(status_code=403, detail="Only admins can compute benchmarks")
    return compute_benchmarks(db)


@router.get("/")
def list_benchmarks(
    benchmark_type: str = Query("risk_score", description="Benchmark type"),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("benchmarking:read")),
):
    return get_benchmarks(db, benchmark_type)


@router.get("/compare")
def compare(
    benchmark_type: str = Query("risk_score", description="Benchmark type"),
    db: Session = Depends(get_db),
    principal: UserPrincipal | ApiKeyPrincipal = Depends(get_current_principal),
    _scope: None = Depends(require_scope("benchmarking:read")),
):
    return get_org_benchmark_comparison(db, principal.org_id, benchmark_type)
