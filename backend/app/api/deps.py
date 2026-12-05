"""Authentication and role guards, applied to every protected route (hard rule 3, D-48).

The user is re-read from PostgreSQL on every request, so a deactivated account or a logged-out
token is rejected immediately, not when the token expires.
"""

import uuid
from collections.abc import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.core.db import get_db
from app.core.tokens import decode_token
from app.models import User
from app.models.enums import AccountStatus, Role

_bearer = HTTPBearer(auto_error=False)


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)) -> User:
    if creds is None:
        raise ApiError(401, "NOT_AUTHENTICATED", "Please log in.")
    payload = decode_token(creds.credentials)
    if payload is None:
        raise ApiError(401, "NOT_AUTHENTICATED", "Your session has expired. Please log in again.")
    try:
        user = db.get(User, uuid.UUID(payload["sub"]))
    except ValueError:
        user = None
    if user is None or user.token_version != payload["ver"] or user.status != AccountStatus.ACTIVE:
        raise ApiError(401, "NOT_AUTHENTICATED", "Your session has expired. Please log in again.")
    return user


def require_role(*roles: Role) -> Callable[..., User]:
    def guard(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise ApiError(403, "ACCESS_DENIED", "You do not have access to this page.")
        return user

    return guard


participant_only = require_role(Role.PARTICIPANT)
counselor_only = require_role(Role.COUNSELOR)
admin_only = require_role(Role.ADMIN)
