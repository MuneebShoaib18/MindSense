"""Signed access tokens (JWT, HS256) for every protected route (SRDS security NFR, D-48).

A token carries only the user id, role and `token_version`; never names, answers or results.
Logout and deactivation raise the user's `token_version`, so older tokens stop working at once,
without storing tokens in a table (the data model is fixed at 7 tables).
"""

import uuid
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path

import jwt

from app.core.config import get_settings

ALGORITHM = "HS256"


@lru_cache
def _secret() -> str:
    s = get_settings()
    if s.jwt_secret:
        secret = s.jwt_secret
    elif Path(s.jwt_secret_file).is_file():
        secret = Path(s.jwt_secret_file).read_text().strip()
    else:
        raise RuntimeError("JWT signing key missing: set JWT_SECRET or provide the jwt_secret Docker secret.")
    if len(secret) < 32:
        raise RuntimeError("JWT signing key must be at least 32 characters.")
    return secret


def create_token(user_id: uuid.UUID, role: str, token_version: int) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "role": role,
        "ver": token_version,
        "iat": now,
        "exp": now + timedelta(minutes=get_settings().jwt_expiry_minutes),
    }
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM)


def decode_token(token: str) -> dict | None:
    """Return the payload, or None if the token is invalid, tampered with or expired."""
    try:
        return jwt.decode(token, _secret(), algorithms=[ALGORITHM], options={"require": ["sub", "exp", "ver"]})
    except jwt.PyJWTError:
        return None
