from datetime import timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException

from db.models import User
from auth.dependencies import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    get_user_by_username,
    hash_password,
    verify_password,
)


def create_user(db: Session, username: str, password: str):
    existing_user = get_user_by_username(db, username)
    if existing_user:
        raise HTTPException(status_code=409, detail="Username already exists")

    is_first_user = db.query(User).count() == 0

    user = User(
        username=username,
        password_hash=hash_password(password),
        role="admin" if is_first_user else "user",
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def authenticate_user(db: Session, username: str, password: str):
    user = get_user_by_username(db, username)

    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return user


def generate_token(user: User):
    return create_access_token(
        subject=user.username,
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )