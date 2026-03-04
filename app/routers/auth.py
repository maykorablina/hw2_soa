import uuid
from typing import Annotated
import jwt
from jwt.exceptions import InvalidTokenError
from fastapi import APIRouter, Depends, status

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.exceptions import AppException
from app.generated.models import (
    AuthLoginRequest, 
    AuthRefreshRequest, 
    AuthRegisterRequest, 
    AuthRegisterResponse, 
    AuthTokensResponse
)
from app.models.user import User
from app.security import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    create_refresh_token,
    SECRET_KEY, 
    ALGORITHM
)

router = APIRouter(tags=["Auth"])

@router.post("/register", response_model=AuthRegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_user(request: AuthRegisterRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == request.email))
    existing_user = result.scalar()
    if existing_user:
        raise AppException(
            error_code="USER_ALREADY_EXISTS",
            message="User with this email already exists",
            status_code=status.HTTP_409_CONFLICT
        )
    
    new_user = User(
        email=request.email,
        hashed_password=get_password_hash(request.password),
        role=request.role.value if hasattr(request.role, 'value') else request.role
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    return AuthRegisterResponse(id=str(new_user.id), email=new_user.email)

@router.post("/login", response_model=AuthTokensResponse, status_code=status.HTTP_200_OK)
async def login_user(request: AuthLoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar()
    
    if not user or not verify_password(request.password, user.hashed_password):
        raise AppException(
            error_code="INVALID_CREDENTIALS",
            message="Invalid email or password",
            status_code=status.HTTP_401_UNAUTHORIZED
        )
        
    access_token = create_access_token(data={"sub": str(user.id), "role": user.role})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    
    return AuthTokensResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )

@router.post("/refresh", response_model=AuthTokensResponse, status_code=status.HTTP_200_OK)
async def refresh_user_token(request: AuthRefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        payload = jwt.decode(request.refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        token_type = payload.get("type")
        
        if user_id is None or token_type != "refresh":
            raise InvalidTokenError()
    except InvalidTokenError:
        raise AppException(
            error_code="INVALID_TOKEN",
            message="Token is invalid or expired",
            status_code=status.HTTP_401_UNAUTHORIZED
        )
        
    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar()
    if not user:
        raise AppException(
            error_code="INVALID_TOKEN",
            message="Token is invalid or expired",
            status_code=status.HTTP_401_UNAUTHORIZED
        )
        
    access_token = create_access_token(data={"sub": str(user.id), "role": user.role})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    
    return AuthTokensResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )
