"""Signed access tokens (JWT, HS256) for every protected route (SRDS security NFR, D-48).

A token carries only the user id, role and `token_version`; never names, answers or results.
Logout and deactivation raise the user's `token_version`, so older tokens stop working at once,
without storing tokens in a table (the data model is fixed at 7 tables).
"""

import logging
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path

import jwt

from app.core.config import get_settings

ALGORITHM = "HS256"
log = logging.getLogger(__name__)


@lru_cache
def _secret() -> str:
    """Signing key: JWT_SECRET, else the key file, else a random key kept in memory only.

    The in-memory fallback lets a fresh setup work with no extra steps; its only cost is that
    everyone is logged out when the API restarts. Set JWT_SECRET in .env to keep logins across restarts.
    """
    s = get_settings()
    secret = (s.jwt_secret or "").strip()
    if not secret and Path(s.jwt_secret_file).is_file():
        # utf-8-sig drops the byte-order mark that some Windows editors add.
        secret = Path(s.jwt_secret_file).read_text(encoding="utf-8-sig").strip()
    if len(secret) < 32:
        if secret:
            log.warning("JWT signing key is shorter than 32 characters; using a random in-memory key instead.")
        else:
            log.warning("No JWT signing key configured; using a random in-memory key (logins end on restart).")
        secret = secrets.token_urlsafe(48)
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
