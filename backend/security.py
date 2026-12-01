from argon2 import PasswordHasher
from argon2.exceptions import (
    VerificationError,
    InvalidHashError
)

password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(
    password: str,
    hashed_password: str
) -> bool:

    try:
        return password_hasher.verify(
            hashed_password,
            password
        )

    except (VerificationError, InvalidHashError):
        return False
import os
import jwt

from datetime import datetime, timedelta, timezone
from database import engine


SECRET_KEY = os.environ["JWT_SECRET_KEY"]
ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

if len(SECRET_KEY) < 32:
    raise RuntimeError("JWT secret key is too short")


def create_access_token(user_id: int):

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        "iss": "pharmalead-ai",
        "aud": "pharmalead-api"
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_access_token(token: str):

    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer="pharmalead-ai",
        audience="pharmalead-api",
        options={
            "require": [
                "sub", "iat", "exp", "iss", "aud"
            ]
        }
    )