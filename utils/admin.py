from fastapi import Depends, HTTPException

from auth.dependencies import get_current_user_from_cookie
from db.models import User


def require_admin_metrics(
    current_user: User = Depends(get_current_user_from_cookie),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required",
        )

    return current_user