from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
import jwt
from typing import Optional

from app.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from typing import Annotated, List

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def get_current_user_token_payload(token: str = Depends(oauth2_scheme)) -> dict:
    from app.exceptions import AppException
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        token_type = payload.get("type")
        if user_id is None or token_type != "access":
            raise AppException(
                error_code="INVALID_TOKEN",
                message="Token is invalid or expired",
                status_code=status.HTTP_401_UNAUTHORIZED
            )
        return payload
    except Exception:
        raise AppException(
            error_code="INVALID_TOKEN",
            message="Token is invalid or expired",
            status_code=status.HTTP_401_UNAUTHORIZED
        )

def get_current_user_id(payload: dict = Depends(get_current_user_token_payload)) -> str:
    return payload["sub"]

class RoleChecker:
    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, payload: dict = Depends(get_current_user_token_payload)) -> dict:
        from app.exceptions import AppException
        user_role = payload.get("role")
        if user_role not in self.allowed_roles:
            raise AppException(
                error_code="ACCESS_DENIED",
                message=f"Access denied, requires one of: {self.allowed_roles}",
                status_code=status.HTTP_403_FORBIDDEN
            )
        return payload
