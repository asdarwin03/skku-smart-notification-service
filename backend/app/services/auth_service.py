import os

from dotenv import load_dotenv
from fastapi import Header, HTTPException

from ..models import User
from ..repository import get_user

load_dotenv()

LOCAL_AUTH_TOKEN = os.getenv("LOCAL_AUTH_TOKEN", "local-dev-token")


def login() -> dict:
    user = get_user()
    return {"token": LOCAL_AUTH_TOKEN, "user": user, "is_new_user": user.is_new_user}


def require_user(authorization: str | None = Header(default=None)) -> User:
    if authorization != f"Bearer {LOCAL_AUTH_TOKEN}":
        raise HTTPException(status_code=401, detail="인증 세션이 유효하지 않습니다.")
    return get_user()
