import logging
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from db.models import User
from utils.email import send_verification_email, smtp_configured

logger = logging.getLogger(__name__)

VERIFICATION_TOKEN_HOURS = 24
RESERVED_USERNAMES = frozenset({"admin", "administrator", "root", "system"})


def normalize_email(email: str) -> str:
    return email.strip().lower()


def email_to_username(db: Session, email: str) -> str:
    local = email.split("@", 1)[0]
    base = re.sub(r"[^a-z0-9]", "", local.lower()) or "user"
    base = base[:24]
    if base in RESERVED_USERNAMES:
        base = f"{base}1"
    candidate = base
    suffix = 1

    while (
        db.query(User).filter(User.username == candidate).first()
        or candidate in RESERVED_USERNAMES
    ):
        candidate = f"{base}{suffix}"
        suffix += 1

    return candidate


def issue_verification_token(user: User, db: Session) -> str:
    token = secrets.token_urlsafe(32)
    user.email_verification_token = token
    user.email_verification_expires_at = datetime.now(timezone.utc) + timedelta(
        hours=VERIFICATION_TOKEN_HOURS
    )
    user.email_verified = False
    db.commit()
    return token


def send_user_verification_email(user: User, token: str) -> bool:
    if not user.email:
        return False

    sent = send_verification_email(user.email, token=token)
    if not sent and not smtp_configured():
        frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
        logger.warning(
            "SMTP not configured — verification link for %s: %s/verify-email?token=%s",
            user.email,
            frontend_url,
            token,
        )
        return True
    return sent


def verify_email_token(db: Session, token: str) -> User:
    if not token:
        raise HTTPException(status_code=400, detail="Verification token is required")

    user = db.query(User).filter(User.email_verification_token == token).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired verification link")

    expires = user.email_verification_expires_at
    if expires:
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires < datetime.now(timezone.utc):
            raise HTTPException(
                status_code=400,
                detail="Verification link has expired — request a new one",
            )

    user.email_verified = True
    user.email_verification_token = None
    user.email_verification_expires_at = None
    db.commit()
    db.refresh(user)
    return user


def ensure_email_verified(user: User):
    if not user.email:
        return

    if not user.email_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email before logging in. Check your inbox for the confirmation link.",
        )
