import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
import models
import schemas
import auth as auth_lib
from services.audit_service import log_action

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=schemas.TokenResponse)
def register(req: schemas.RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == req.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    org = models.Organization(name=req.org_name, gstin=req.org_gstin, email=req.email)
    db.add(org)
    db.flush()

    user = models.User(
        org_id=org.id,
        email=req.email,
        password_hash=auth_lib.hash_password(req.password),
        full_name=req.full_name,
        role=models.UserRole.ADMIN,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = auth_lib.create_access_token({"sub": user.id})
    log_action(db, org.id, user.id, "user.register", "user", user.id)
    return schemas.TokenResponse(access_token=token)


@router.post("/login", response_model=schemas.TokenResponse)
def login(req: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == req.email).first()
    if not user or not auth_lib.verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    user.last_login = datetime.now(timezone.utc)
    db.commit()

    token = auth_lib.create_access_token({"sub": user.id})
    log_action(db, user.org_id, user.id, "user.login", "user", user.id)
    return schemas.TokenResponse(access_token=token)


@router.get("/me", response_model=schemas.UserResponse)
def get_me(user: models.User = Depends(auth_lib.get_current_user)):
    return user


@router.post("/change-password")
def change_password(
    req: schemas.ChangePasswordRequest,
    user: models.User = Depends(auth_lib.get_current_user),
    db: Session = Depends(get_db),
):
    if not auth_lib.verify_password(req.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = auth_lib.hash_password(req.new_password)
    db.commit()
    log_action(db, user.org_id, user.id, "user.change_password", "user", user.id)
    return {"message": "Password changed"}
