from fastapi import HTTPException
from time import time
from db.models import User

login_attempts = {}
MAX_ATTEMPTS = 5
WINDOW_SECONDS = 60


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