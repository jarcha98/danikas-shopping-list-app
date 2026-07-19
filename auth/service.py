from datetime import timedelta
import re
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from fastapi import HTTPException

from db.models import User
from auth.dependencies import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    get_user_by_email,
    get_user_by_username,
    hash_password,
    verify_password,
)
from auth.password import validate_password_strength
from auth.verification import (
    RESERVED_USERNAMES,
    email_to_username,
    ensure_email_verified,
    issue_verification_token,
    normalize_email,
    send_user_verification_email,
)


def create_user_with_email(db: Session, email: str, password: str):
    normalized = normalize_email(email)

    if not normalized or "@" not in normalized:
        raise HTTPException(status_code=400, detail="A valid email address is required")

    existing = get_user_by_email(db, normalized)
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    try:
        validate_password_strength(password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    is_first_user = db.query(User).count() == 0
    username = email_to_username(db, normalized)

    user = User(
        username=username,
        password_hash=hash_password(password),
        role="admin" if is_first_user else "user",
        email=normalized,
        email_verified=False,
        email_alerts_enabled=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = issue_verification_token(user, db)
    send_user_verification_email(user, token)

    return user


def create_user(db: Session, username: str, password: str, email: str = ""):
    """Legacy signup helper — prefer create_user_with_email."""
    if email:
        return create_user_with_email(db, email, password)

    existing_user = get_user_by_username(db, username)
    if existing_user:
        raise HTTPException(status_code=409, detail="Username already exists")

    try:
        validate_password_strength(password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    is_first_user = db.query(User).count() == 0

    if username.strip().lower() in RESERVED_USERNAMES and not is_first_user:
        raise HTTPException(status_code=400, detail="That username is reserved")

    user = User(
        username=username,
        password_hash=hash_password(password),
        role="admin" if is_first_user else "user",
        email_verified=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def update_user_profile(
    db: Session,
    user: User,
    email: str,
    email_alerts_enabled: bool,
):
    normalized_email = normalize_email(email) if email else None

    if email_alerts_enabled and not normalized_email:
        raise HTTPException(
            status_code=400,
            detail="Add an email address to enable price alerts",
        )

    if normalized_email and normalized_email != user.email:
        existing = get_user_by_email(db, normalized_email)
        if existing and existing.id != user.id:
            raise HTTPException(status_code=409, detail="Email is already in use")

        user.email = normalized_email
        user.email_verified = False
        token = issue_verification_token(user, db)
        send_user_verification_email(user, token)
    elif normalized_email:
        user.email = normalized_email

    user.email_alerts_enabled = email_alerts_enabled and bool(user.email)

    db.commit()
    db.refresh(user)

    return user


def authenticate_user(db: Session, email_or_username: str, password: str):
    identifier = email_or_username.strip()
    user = None

    if "@" in identifier:
        user = get_user_by_email(db, normalize_email(identifier))
    else:
        user = get_user_by_username(db, identifier)

    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    ensure_email_verified(user)
    return user


def change_user_password(db: Session, user: User, current_password: str, new_password: str):
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(status_code=401, detail="Current password is incorrect")

    if current_password == new_password:
        raise HTTPException(
            status_code=400,
            detail="New password must be different from your current password",
        )

    try:
        validate_password_strength(new_password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    user.password_hash = hash_password(new_password)
    user.password_changed_at = datetime.now(timezone.utc)
    user.session_version = int(getattr(user, "session_version", 0)) + 1
    db.commit()
    db.refresh(user)
    return user


def generate_token(user: User):
    return create_access_token(
        subject=user.username,
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        session_version=int(getattr(user, "session_version", 0)),
    )


VALID_ROLES = frozenset({"admin", "user"})


def set_user_role(db: Session, target_user: User, new_role: str, acting_user: User) -> User:
    if acting_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    if new_role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail="Role must be admin or user")

    if target_user.role == new_role:
        return target_user

    if target_user.id == acting_user.id and new_role == "user":
        raise HTTPException(
            status_code=400,
            detail="You cannot remove your own administrator access",
        )

    if target_user.role == "admin" and new_role == "user":
        admin_count = db.query(User).filter(User.role == "admin").count()
        if admin_count <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot demote the last administrator",
            )

    target_user.role = new_role
    db.commit()
    db.refresh(target_user)
    return target_user
