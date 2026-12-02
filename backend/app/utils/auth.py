"""JWT helpers + @login_required decorator."""
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, request

from .errors import ApiError


def create_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(hours=current_app.config["JWT_EXPIRES_HOURS"]),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")


def _user_id_from_header():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        payload = jwt.decode(header[7:], current_app.config["JWT_SECRET"], algorithms=["HS256"])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise ApiError("Invalid or expired token. Please log in again.", 401)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_id = _user_id_from_header()
        if not user_id:
            raise ApiError("Login required", 401)
        g.user_id = user_id
        return fn(*args, **kwargs)

    return wrapper


def login_optional(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.user_id = _user_id_from_header()
        return fn(*args, **kwargs)

    return wrapper
