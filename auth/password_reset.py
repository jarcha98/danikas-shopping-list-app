import logging
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from auth.password import validate_password_strength
from auth.verification import normalize_email
from db.models import User
from auth.dependencies import hash_password
from utils.email import send_password_reset_email, smtp_configured

logger = logging.getLogger(__name__)
PASSWORD_RESET_TOKEN_HOURS = 2


def issue_password_reset(email: str, db: Session) -> None:
    normalized = normalize_email(email)
    user = db.query(User).filter(User.email == normalized).first()
    if not user or not user.email_verified:
        return

    token = secrets.token_urlsafe(32)
    user.password_reset_token = token
    user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(
        hours=PASSWORD_RESET_TOKEN_HOURS
    )
    db.commit()

    sent = send_password_reset_email(user.email, token=token)
    if not sent and not smtp_configured():
        frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
        logger.warning(
            "SMTP not configured — password reset link for %s: %s/reset-password?token=%s",
            user.email,
            frontend_url,
            token,
        )


def reset_password_with_token(token: str, new_password: str, db: Session) -> None:
    if not token:
        raise HTTPException(status_code=400, detail="Reset token is required")

    user = db.query(User).filter(User.password_reset_token == token).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired reset link")

    expires = user.password_reset_expires_at
    if not expires:
        raise HTTPException(status_code=400, detail="Invalid or expired reset link")
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset link has expired")

    try:
        validate_password_strength(new_password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    user.password_hash = hash_password(new_password)
    user.password_changed_at = datetime.now(timezone.utc)
    user.session_version = int(getattr(user, "session_version", 0)) + 1
    user.password_reset_token = None
    user.password_reset_expires_at = None
    db.commit()
