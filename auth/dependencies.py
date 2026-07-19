import os
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status, Cookie
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from db.models import User
from db.session import get_db

logger = logging.getLogger(__name__)

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = 7
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").lower() == "true"
# SameSite=none requires Secure; use lax for local HTTP (COOKIE_SECURE=false).
COOKIE_SAMESITE = os.getenv(
    "COOKIE_SAMESITE", "lax" if not COOKIE_SECURE else "none"
)

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is not set")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


def create_refresh_token(subject: str, session_version: int = 0) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    payload = {
        "sub": subject,
        "exp": expire,
        "type": "refresh",
        "sv": session_version,
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    subject: str, expires_delta: Optional[timedelta] = None, session_version: int = 0
) -> str:
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta if expires_delta else timedelta(minutes=15)
    )

    payload = {
        "sub": subject,
        "iat": now,     # issued at
        "exp": expire,  # expiry
        "sv": session_version,
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_user_by_username(db: Session, username: str):
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str):
    normalized = email.strip().lower()
    return db.query(User).filter(User.email == normalized).first()


def serialize_user(user: User):
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "email": user.email or "",
        "email_verified": bool(user.email_verified),
        "email_alerts_enabled": bool(user.email_alerts_enabled),
        "has_passkey": len(getattr(user, "passkeys", []) or []) > 0,
        "password_changed_at": user.password_changed_at.isoformat()
        if getattr(user, "password_changed_at", None)
        else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def _decode_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            raise ValueError("Missing subject")
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    payload = _decode_token(token)
    username = payload.get("sub")

    user = get_user_by_username(db, username)
    if not user:
        logger.warning(f"Token valid but user not found: {username}")
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

    session_version = payload.get("sv", 0)
    if session_version != int(getattr(user, "session_version", 0)):
        raise HTTPException(status_code=401, detail="Session expired")

    return user


def get_current_user_from_cookie(
    access_token: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db),
):
    if not access_token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    payload = _decode_token(access_token)
    username = payload.get("sub")

    user = get_user_by_username(db, username)
    if not user:
        logger.warning(f"Cookie token valid but user not found: {username}")
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")

    session_version = payload.get("sv", 0)
    if session_version != int(getattr(user, "session_version", 0)):
        raise HTTPException(status_code=401, detail="Session expired")

    return user