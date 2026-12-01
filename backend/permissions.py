from fastapi import Depends, HTTPException
from auth import get_current_user
from models import User


def require_roles(*allowed_roles):

    def check_permission(
        user: User = Depends(get_current_user)
    ):

        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Access denied"
            )

        return user

    return check_permission