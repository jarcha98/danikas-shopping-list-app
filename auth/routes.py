import logging

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from auth.dependencies import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    ALGORITHM,
    COOKIE_SAMESITE,
    COOKIE_SECURE,
    SECRET_KEY,
    create_refresh_token,
    get_current_user,
    get_current_user_from_cookie,
    get_user_by_username,
    serialize_user,
)
from auth.schemas import LoginRequest, SignupRequest
from auth.service import authenticate_user, create_user, generate_token
from auth.utils import check_rate_limit, clear_rate_limit, require_admin
from db.models import User
from db.session import get_db
from utils.responses import success_response

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/signup", status_code=201)
def signup(request: SignupRequest, db: Session = Depends(get_db)):
    username = request.username.strip()
    password = request.password

    if not username:
        raise HTTPException(status_code=400, detail="Username is required")

    if len(password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 8 characters",
        )

    user = create_user(db, username, password)

    logger.info(f"User created: {username} (role={user.role})")

    return success_response(
        data={"user": serialize_user(user)},
        message="User created",
    )


@router.post("/login")
def login(request: LoginRequest, db: Session = Depends(get_db)):
    username = request.username.strip()
    password = request.password
    ip = "global"

    logger.info(f"Login attempt for user: {username}")

    check_rate_limit(ip)

    user = authenticate_user(db, username, password)
    access_token = generate_token(user)

    clear_rate_limit(ip)

    logger.info(f"Login successful for user: {username}")

    return success_response(
        data={
            "access_token": access_token,
            "token_type": "bearer",
        },
    )


@router.get("/me")
def read_me(current_user: User = Depends(get_current_user)):
    return success_response(
        data={"user": serialize_user(current_user)},
    )


@router.get("/users")
def get_users(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_admin(current_user)

    users = db.query(User).order_by(User.id.asc()).all()

    return success_response(
        data={
            "users": [serialize_user(user) for user in users],
            "count": len(users),
            "requested_by": current_user.username,
        },
    )


@router.post("/login-cookie")
def login_cookie(
    request: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    username = request.username.strip()
    password = request.password
    ip = "global"

    logger.info(f"Cookie login attempt for user: {username}")

    check_rate_limit(ip)

    user = authenticate_user(db, username, password)
    access_token = generate_token(user)
    refresh_token = create_refresh_token(user.username)

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=60 * 60 * 24 * 7,
        path="/",
    )

    clear_rate_limit(ip)

    logger.info(f"Cookie login successful for user: {username}")

    return success_response(message="Logged in with cookie")


@router.get("/me-cookie")
def me_cookie(current_user: User = Depends(get_current_user_from_cookie)):
    return success_response(
        data={"user": serialize_user(current_user)},
    )


@router.get("/users-cookie")
def get_users_cookie(
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    require_admin(current_user)

    users = db.query(User).order_by(User.id.asc()).all()

    return success_response(
        data={
            "users": [serialize_user(user) for user in users],
            "count": len(users),
            "requested_by": current_user.username,
        },
    )


@router.delete("/users-cookie/{user_id}")
def delete_user_cookie(
    user_id: int,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    require_admin(current_user)

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot delete your own account",
        )

    logger.info(f"Admin {current_user.username} deleting user {user_id}")

    db.delete(user)
    db.commit()

    users = db.query(User).order_by(User.id.asc()).all()

    return success_response(
        data={
            "users": [serialize_user(u) for u in users],
            "count": len(users),
            "requested_by": current_user.username,
        },
        message=f"User {user_id} deleted",
    )


@router.post("/logout-cookie")
def logout_cookie(response: Response):
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path="/",
    )

    response.delete_cookie(
        key="refresh_token",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path="/",
    )

    return success_response(message="Logged out")


@router.post("/refresh")
def refresh_token_endpoint(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    if not refresh_token:
        raise HTTPException(status_code=401, detail="No refresh token")

    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])

        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")

        username = payload.get("sub")
        if not username:
            raise HTTPException(status_code=401, detail="Invalid token")

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user = get_user_by_username(db, username)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    new_access_token = generate_token(user)

    response.set_cookie(
        key="access_token",
        value=new_access_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    logger.info(f"Access token refreshed for user: {username}")

    return success_response(message="Token refreshed")
