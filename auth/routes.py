import logging

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from jose import JWTError, jwt
from sqlalchemy.orm import Session, joinedload

from auth.dependencies import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    ALGORITHM,
    COOKIE_SAMESITE,
    COOKIE_SECURE,
    SECRET_KEY,
    create_refresh_token,
    get_current_user,
    get_current_user_from_cookie,
    get_user_by_email,
    get_user_by_username,
    serialize_user,
)
from auth.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    PasskeyLoginVerifyRequest,
    PasskeyRegisterVerifyRequest,
    ProfileUpdateRequest,
    ResetPasswordRequest,
    ResendVerificationRequest,
    RoleUpdateRequest,
    SignupRequest,
    VerifyEmailRequest,
)
from auth.service import (
    authenticate_user,
    change_user_password,
    create_user_with_email,
    generate_token,
    set_user_role,
    update_user_profile,
)
from auth.password_reset import issue_password_reset, reset_password_with_token
from auth.utils import (
    check_forgot_password_rate_limit,
    check_rate_limit,
    clear_rate_limit,
    require_admin,
)
from auth.verification import (
    issue_verification_token,
    normalize_email,
    send_user_verification_email,
    verify_email_token,
)
from db.models import User
from db.session import get_db
from utils.responses import success_response

router = APIRouter()
logger = logging.getLogger(__name__)


def set_auth_cookies(response: Response, user: User):
    access_token = generate_token(user)
    refresh_token = create_refresh_token(
        user.username, int(getattr(user, "session_version", 0))
    )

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


@router.post("/signup", status_code=201)
def signup(request: SignupRequest, db: Session = Depends(get_db)):
    user = create_user_with_email(db, request.email, request.password)

    logger.info(f"User registered: {user.email} (verification sent)")

    return success_response(
        data={"user": serialize_user(user)},
        message="Check your email to confirm your account before logging in.",
    )


@router.post("/verify-email")
def verify_email(request: VerifyEmailRequest, db: Session = Depends(get_db)):
    user = verify_email_token(db, request.token)

    logger.info(f"Email verified for user {user.id}")

    return success_response(
        data={"user": serialize_user(user)},
        message="Email confirmed — you can log in now.",
    )


@router.post("/resend-verification")
def resend_verification(
    request: ResendVerificationRequest,
    db: Session = Depends(get_db),
):
    email = normalize_email(request.email)
    user = get_user_by_email(db, email)

    if user and not user.email_verified:
        token = issue_verification_token(user, db)
        send_user_verification_email(user, token)

    return success_response(
        message="If an unverified account exists for that email, we sent a new confirmation link.",
    )


@router.post("/forgot-password")
def forgot_password(request: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = normalize_email(request.email)
    check_forgot_password_rate_limit(email)
    issue_password_reset(email, db)
    return success_response(
        message="If an account exists for that email, we sent a reset link.",
    )


@router.post("/reset-password")
def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
    reset_password_with_token(request.token, request.new_password, db)
    return success_response(message="Password reset — you can log in now.")


@router.post("/login")
def login(request: LoginRequest, db: Session = Depends(get_db)):
    email = request.email.strip()
    password = request.password
    ip = "global"

    logger.info(f"Login attempt for user: {email}")

    check_rate_limit(ip)

    user = authenticate_user(db, email, password)
    access_token = generate_token(user)

    clear_rate_limit(ip)

    logger.info(f"Login successful for user: {email}")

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
    email = request.email.strip()
    password = request.password
    ip = "global"

    logger.info(f"Cookie login attempt for user: {email}")

    check_rate_limit(ip)

    user = authenticate_user(db, email, password)
    set_auth_cookies(response, user)

    clear_rate_limit(ip)

    logger.info(f"Cookie login successful for user: {email}")

    return success_response(
        data={"user": serialize_user(user)},
        message="Logged in",
    )


@router.post("/passkey/register/options")
def passkey_register_options(
    current_user: User = Depends(get_current_user_from_cookie),
):
    from auth.passkeys import begin_passkey_registration

    result = begin_passkey_registration(current_user)
    return success_response(data=result)


@router.post("/passkey/register/verify")
def passkey_register_verify(
    request: PasskeyRegisterVerifyRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    from auth.passkeys import complete_passkey_registration

    passkey = complete_passkey_registration(
        db,
        current_user,
        request.credential,
        request.challenge_key,
    )

    return success_response(
        data={"passkey_id": passkey.id},
        message="Passkey added — you can use Face ID to sign in next time.",
    )


@router.post("/passkey/login/options")
def passkey_login_options(db: Session = Depends(get_db)):
    from auth.passkeys import begin_passkey_login

    result = begin_passkey_login(db)
    return success_response(data=result)


@router.post("/passkey/login/verify")
def passkey_login_verify(
    request: PasskeyLoginVerifyRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    from auth.passkeys import complete_passkey_login

    user = complete_passkey_login(
        db,
        request.credential,
        request.challenge_key,
    )
    set_auth_cookies(response, user)

    return success_response(
        data={"user": serialize_user(user)},
        message="Signed in with passkey",
    )


@router.get("/me-cookie")
def me_cookie(
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .options(joinedload(User.passkeys))
        .filter(User.id == current_user.id)
        .first()
    )

    return success_response(
        data={"user": serialize_user(user or current_user)},
    )


@router.put("/profile-cookie")
def update_profile_cookie(
    request: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    user = update_user_profile(
        db,
        current_user,
        request.email,
        request.email_alerts_enabled,
    )

    logger.info(f"User {user.username} updated profile (alerts={user.email_alerts_enabled})")

    message = "Profile updated"
    if user.email and not user.email_verified:
        message = "Profile updated — confirm your new email address to keep alerts working."

    return success_response(
        data={"user": serialize_user(user)},
        message=message,
    )


@router.post("/change-password-cookie")
def change_password_cookie(
    request: ChangePasswordRequest,
    response: Response,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    user = change_user_password(
        db,
        current_user,
        request.current_password,
        request.new_password,
    )
    set_auth_cookies(response, user)
    logger.info("User %s changed password", current_user.username)
    return success_response(
        message="Password updated. Other sessions were signed out for security."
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

    if user.role == "admin":
        admin_count = db.query(User).filter(User.role == "admin").count()
        if admin_count <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot delete the last administrator",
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


@router.patch("/users-cookie/{user_id}/role")
def update_user_role_cookie(
    user_id: int,
    request: RoleUpdateRequest,
    current_user: User = Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    require_admin(current_user)

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    updated = set_user_role(db, user, request.role.strip().lower(), current_user)

    logger.info(
        f"Admin {current_user.username} set user {user_id} ({user.username}) "
        f"role to {updated.role}"
    )

    users = db.query(User).order_by(User.id.asc()).all()

    action = "promoted to administrator" if updated.role == "admin" else "demoted to member"
    return success_response(
        data={
            "user": serialize_user(updated),
            "users": [serialize_user(u) for u in users],
            "count": len(users),
            "requested_by": current_user.username,
        },
        message=f"{updated.username} {action}",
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
        session_version = int(payload.get("sv", 0))
        if not username:
            raise HTTPException(status_code=401, detail="Invalid token")

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user = get_user_by_username(db, username)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    if session_version != int(getattr(user, "session_version", 0)):
        raise HTTPException(status_code=401, detail="Session expired")

    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Email not verified")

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
