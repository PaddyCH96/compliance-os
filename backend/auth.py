import logging
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, Header, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from sqlalchemy.orm import Session

import config
from database import get_db
import models
import services.api_platform_service as api_platform_service
from principal import ApiKeyPrincipal, UserPrincipal, Principal

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)

def get_api_key_header(x_api_key: Optional[str] = Header(default=None, alias="X-API-Key")) -> Optional[str]:
    return x_api_key


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    pwd_hash = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${pwd_hash}"


def verify_password(plain: str, hashed: str) -> bool:
    try:
        salt, pwd_hash = hashed.split("$", 1)
        return hashlib.sha256((salt + plain).encode()).hexdigest() == pwd_hash
    except (ValueError, AttributeError):
        return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode["exp"] = expire
    return jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        return payload
    except JWTError as e:
        logger.warning("Token decode error: %s", str(e))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> models.User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> Optional[models.User]:
    if credentials is None:
        return None
    try:
        return get_current_user(credentials=credentials, db=db)
    except HTTPException:
        return None


def require_role(*roles: str):
    def checker(user: models.User = Depends(get_current_user)):
        if user.role.value not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return checker


def org_filter(query, model, user: models.User):
    return query.filter(model.org_id == user.org_id)


def get_current_principal(
    x_api_key: Optional[str] = Depends(get_api_key_header),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> Principal:
    if x_api_key and x_api_key.strip():
        record = api_platform_service.validate_api_key(db, x_api_key)
        if record:
            return ApiKeyPrincipal(
                api_key_id=record.id,
                org_id=record.org_id,
                scopes=record.scopes or ["*"],
                rate_limit=record.rate_limit,
            )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    if credentials:
        user = get_current_user(credentials=credentials, db=db)
        return UserPrincipal(
            user_id=user.id,
            org_id=user.org_id,
            role=user.role.value,
        )

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")


def require_scope(*required_scopes: str):
    def checker(principal: Principal = Depends(get_current_principal)):
        if isinstance(principal, ApiKeyPrincipal):
            if not any(s in principal.scopes or "*" in principal.scopes for s in required_scopes):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SCOPE_MISSING")
        return principal
    return checker
