from fastapi import HTTPException
from time import time
from db.models import User

login_attempts = {}
MAX_ATTEMPTS = 5
WINDOW_SECONDS = 60
forgot_password_attempts = {}
FORGOT_PASSWORD_MAX_ATTEMPTS = 5
FORGOT_PASSWORD_WINDOW_SECONDS = 15 * 60


def require_admin(user: User):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")


def check_rate_limit(ip: str):
    attempts = login_attempts.get(ip, [])
    attempts = [t for t in attempts if time() - t < WINDOW_SECONDS]

    if len(attempts) >= MAX_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Too many login attempts")

    attempts.append(time())
    login_attempts[ip] = attempts


def clear_rate_limit(ip: str):
    login_attempts[ip] = []


def check_forgot_password_rate_limit(key: str):
    attempts = forgot_password_attempts.get(key, [])
    attempts = [t for t in attempts if time() - t < FORGOT_PASSWORD_WINDOW_SECONDS]

    if len(attempts) >= FORGOT_PASSWORD_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=429,
            detail="Too many reset requests. Please try again later.",
        )

    attempts.append(time())
    forgot_password_attempts[key] = attempts