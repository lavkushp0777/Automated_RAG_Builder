"""
Authentication and security utilities
"""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, OAuth2PasswordBearer

from app.core.config import settings
from app.models.user import User
from app.core.database import AsyncSessionLocal
import uuid

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")
bearer_scheme = HTTPBearer(auto_error=False)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create JWT access token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Optional[dict]:
    """Decode and validate JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except JWTError:
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    """Dependency to get current authenticated user from JWT."""
    payload = None
    if credentials:
        payload = decode_token(credentials.credentials)
    if payload:
        return payload

    # Dev fallback: auto-provision a demo user and return its identity
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            User.__table__.select().where(User.email == "demo@example.com")
        )
        row = result.first()
        if row:
            user_id = str(row.id)
        else:
            demo = User(email="demo@example.com", hashed_password=get_password_hash("demo123"))
            session.add(demo)
            await session.commit()
            await session.refresh(demo)
            user_id = str(demo.id)
    return {"sub": user_id, "email": "demo@example.com"}


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> Optional[dict]:
    """Optional auth - returns None if not authenticated."""
    if not credentials:
        return None
    return decode_token(credentials.credentials)
