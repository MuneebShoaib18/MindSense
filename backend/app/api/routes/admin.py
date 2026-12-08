"""Account management for the Admin (UC-09; SFR-024 to SFR-026).

Admins see account data only: never answers, audio, results, notifications or notes (hard rule 3).
"""

import secrets
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import admin_only
from app.api.errors import ApiError
from app.api.schemas import AdminActionIn, AdminUserOut, AdminUsersOut
from app.core.db import get_db
from app.models import User
from app.models.enums import AccountStatus, Role
from app.services.notifications import mark_undeliverable_for_counselor

router = APIRouter(prefix="/admin", tags=["admin"])

_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I confusion


def new_invite_code(db: Session) -> str:
    while True:
        raw = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(10))
        code = f"MS-{raw[:5]}-{raw[5:]}"
        if not db.scalar(select(User.id).where(User.invite_code == code)):
            return code


def _out(u: User) -> AdminUserOut:
    return AdminUserOut.model_validate(u, from_attributes=True)


@router.get("/users", response_model=AdminUsersOut, response_model_exclude_none=True)
def list_users(
    role: Role | None = None,
    status: AccountStatus | None = None,
    search: str | None = None,
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
) -> AdminUsersOut:
    q = select(User).order_by(User.created_at.desc())
    if role:
        q = q.where(User.role == role)
    if status:
        q = q.where(User.status == status)
    if search and search.strip():
        like = f"%{search.strip()}%"
        q = q.where(or_(User.full_name.ilike(like), User.email.ilike(like)))
    return AdminUsersOut(users=[_out(u) for u in db.scalars(q.limit(500))])


# Allowed status changes: action -> (statuses it may start from, resulting status)
_TRANSITIONS = {
    "APPROVE": ({AccountStatus.PENDING}, AccountStatus.ACTIVE),
    "REJECT": ({AccountStatus.PENDING}, AccountStatus.DEACTIVATED),
    "ACTIVATE": ({AccountStatus.DEACTIVATED}, AccountStatus.ACTIVE),
    "DEACTIVATE": ({AccountStatus.ACTIVE, AccountStatus.PENDING}, AccountStatus.DEACTIVATED),
}


@router.patch("/users/{user_id}", response_model=AdminUserOut, response_model_exclude_none=True)
def change_user(
    user_id: uuid.UUID, body: AdminActionIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)
) -> AdminUserOut:
    target = db.get(User, user_id, with_for_update=True)
    if target is None:
        raise ApiError(404, "USER_NOT_FOUND", "No account with this id.")
    if target.id == admin.id:
        raise ApiError(409, "CANNOT_DEACTIVATE_SELF", "You cannot change your own account status.")
    if body.action in ("APPROVE", "REJECT") and target.role != Role.COUNSELOR:
        raise ApiError(409, "INVALID_STATUS_CHANGE", "Only counselor accounts are approved or rejected.")
    allowed_from, new_status = _TRANSITIONS[body.action]
    if target.status not in allowed_from:
        raise ApiError(409, "INVALID_STATUS_CHANGE", f"Cannot {body.action.lower()} a {target.status} account.")

    target.status = new_status
    if new_status == AccountStatus.ACTIVE and target.role == Role.COUNSELOR and not target.invite_code:
        target.invite_code = new_invite_code(db)  # created on approval (UC-09)
    if new_status == AccountStatus.DEACTIVATED:
        target.token_version += 1  # ends their sessions at once
        if target.role == Role.COUNSELOR:
            mark_undeliverable_for_counselor(db, target.id)
    db.commit()
    return _out(target)
