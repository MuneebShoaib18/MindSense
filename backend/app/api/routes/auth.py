"""Registration, login and logout (UC-01, UC-02; SFR-001, SFR-002)."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.api.errors import ApiError
from app.api.schemas import LoginIn, LoginOut, MeOut, RegisterIn, RegisterOut
from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import hash_password, verify_password
from app.core.tokens import create_token
from app.models import Consent, User
from app.models.enums import AccountStatus, Role

router = APIRouter(prefix="/auth", tags=["auth"])

# Verified against when the email is unknown, so a wrong email and a wrong password take the same time.
_DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password-1")


@router.post("/register", status_code=201, response_model=RegisterOut)
def register(body: RegisterIn, db: Session = Depends(get_db)) -> RegisterOut:
    email = body.email.lower()
    if db.scalar(select(User.id).where(func.lower(User.email) == email)):
        raise ApiError(409, "EMAIL_EXISTS", "An account with this email already exists.")

    # Counselors wait for admin verification of their license (UC-09); participants start ACTIVE.
    status = AccountStatus.ACTIVE if body.role == Role.PARTICIPANT else AccountStatus.PENDING
    user = User(
        full_name=body.full_name,
        email=email,
        password_hash=hash_password(body.password),
        role=body.role,
        status=status,
        license_no=body.license_no,
        institution=body.institution,
    )
    db.add(user)
    db.flush()
    if body.role == Role.PARTICIPANT:
        # Exactly one consent row per participant; nothing is granted or shared until they choose (UC-03).
        db.add(Consent(participant_id=user.id, policy_version=get_settings().consent_policy_version))
    db.commit()
    return RegisterOut(user_id=user.id, status=status)


@router.post("/login", response_model=LoginOut)
def login(body: LoginIn, db: Session = Depends(get_db)) -> LoginOut:
    user = db.scalar(select(User).where(func.lower(User.email) == body.email.strip().lower()))
    if user is None:
        verify_password(body.password, _DUMMY_HASH)
        raise ApiError(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")
    if not verify_password(body.password, user.password_hash):
        raise ApiError(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")
    # Account status is revealed only after a correct password.
    if user.status == AccountStatus.PENDING:
        raise ApiError(403, "ACCOUNT_PENDING", "Your counselor account is waiting for admin approval.")
    if user.status == AccountStatus.DEACTIVATED:
        raise ApiError(403, "ACCOUNT_DEACTIVATED", "This account has been deactivated. Contact the administrator.")
    return LoginOut(token=create_token(user.id, user.role, user.token_version), role=user.role, status=user.status)


@router.post("/logout", status_code=204)
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)) -> Response:
    # Ends every session of this user: tokens carrying the old version are rejected from now on (D-48).
    user.token_version += 1
    db.commit()
    return Response(status_code=204)


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(current_user)) -> MeOut:
    return MeOut(
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        status=user.status,
        invite_code=user.invite_code if user.role == Role.COUNSELOR else None,
    )
