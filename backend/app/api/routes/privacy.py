"""Consent, counselor linking, sharing toggle and account deletion (UC-03; SFR-004 to SFR-006, D-43, D-44).

A counselor's access is decided only by the participant's `consents` row. Every change that ends
a counselor's access applies the same "sharing off" rules (`revoke_counselor_access`).
"""

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.deps import current_user, participant_only
from app.api.errors import ApiError
from app.api.schemas import ConsentIn, ConsentOut, CounselorSummary, DeleteAccountIn, LinkIn, SharingIn
from app.core.config import get_settings
from app.core.db import get_db
from app.models import CheckInSession, Consent, User
from app.models import Response as Answer
from app.models.enums import AccountStatus, Role
from app.services.audio_erasure import erase_response_audio
from app.services.notifications import mark_undeliverable_for_counselor, revoke_counselor_access

router = APIRouter(tags=["privacy"])


def _consent(db: Session, participant: User) -> Consent:
    consent = db.scalar(select(Consent).where(Consent.participant_id == participant.id).with_for_update())
    if consent is None:  # created at registration; recreated defensively if missing
        consent = Consent(participant_id=participant.id, policy_version=get_settings().consent_policy_version)
        db.add(consent)
        db.flush()
    return consent


def _out(db: Session, consent: Consent) -> ConsentOut:
    s = get_settings()
    counselor = db.get(User, consent.counselor_id) if consent.counselor_id else None
    return ConsentOut(
        is_granted=consent.is_granted,
        policy_version=consent.policy_version,
        current_policy_version=s.consent_policy_version,
        sharing_enabled=consent.sharing_enabled,
        counselor=CounselorSummary(
            name=counselor.full_name,
            institution=counselor.institution,
            available=counselor.status == AccountStatus.ACTIVE,
        )
        if counselor
        else None,
        escalation_policy=s.escalation_policy_text,
    )


def _sharing_off(db: Session, consent: Consent) -> None:
    if consent.sharing_enabled and consent.counselor_id:
        revoke_counselor_access(db, consent.participant_id, consent.counselor_id)
    consent.sharing_enabled = False


@router.get("/privacy/consent", response_model=ConsentOut)
def get_consent(user: User = Depends(participant_only), db: Session = Depends(get_db)) -> ConsentOut:
    consent = _consent(db, user)
    db.commit()
    return _out(db, consent)


@router.put("/privacy/consent", response_model=ConsentOut)
def put_consent(body: ConsentIn, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> ConsentOut:
    consent = _consent(db, user)
    if body.is_granted:
        if body.policy_version != get_settings().consent_policy_version:
            raise ApiError(409, "POLICY_VERSION_MISMATCH", "The privacy policy has changed. Please review it again.")
        consent.is_granted = True
        consent.policy_version = body.policy_version
    else:
        # Withdrawing consent also stops sharing (D-48).
        _sharing_off(db, consent)
        consent.is_granted = False
    db.commit()
    return _out(db, consent)


@router.post("/privacy/link", response_model=ConsentOut)
def link_counselor(body: LinkIn, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> ConsentOut:
    consent = _consent(db, user)
    if not consent.is_granted:
        raise ApiError(409, "CONSENT_REQUIRED", "Please accept the privacy policy first.")
    counselor = db.scalar(
        select(User).where(User.invite_code == body.invite_code.strip().upper(), User.role == Role.COUNSELOR)
    )
    if counselor is None:
        raise ApiError(404, "INVALID_INVITE_CODE", "This invite code is not valid.")
    if counselor.status != AccountStatus.ACTIVE:
        raise ApiError(409, "COUNSELOR_UNAVAILABLE", "This counselor is not available right now.")

    if consent.counselor_id != counselor.id:
        # The old counselor loses access under the sharing-off rules; the new one gets no old items (D-44).
        _sharing_off(db, consent)
        consent.counselor_id = counselor.id
    if body.sharing_enabled:
        consent.sharing_enabled = True
    else:
        _sharing_off(db, consent)
    db.commit()
    return _out(db, consent)


@router.patch("/privacy/sharing", response_model=ConsentOut)
def set_sharing(body: SharingIn, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> ConsentOut:
    consent = _consent(db, user)
    if body.sharing_enabled:
        if consent.counselor_id is None:
            raise ApiError(409, "NO_COUNSELOR_LINKED", "Link a counselor with an invite code first.")
        if not consent.is_granted:
            raise ApiError(409, "CONSENT_REQUIRED", "Please accept the privacy policy first.")
        # Restores read access only; withdrawn items are never resent or recreated (D-44).
        consent.sharing_enabled = True
    else:
        _sharing_off(db, consent)
    db.commit()
    return _out(db, consent)


@router.delete("/account", status_code=204)
def delete_account(
    body: DeleteAccountIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Response:
    if not body.confirm:
        raise ApiError(422, "CONFIRMATION_REQUIRED", "Please confirm that you want to delete your account.")
    if user.role == Role.ADMIN:
        raise ApiError(409, "ADMIN_DELETE_NOT_ALLOWED", "Admin accounts cannot be deleted here.")
    if user.role == Role.COUNSELOR:
        mark_undeliverable_for_counselor(db, user.id)
        # Linked participants keep their data; their link is cleared (FK SET NULL) and sharing stops.
        db.execute(update(Consent).where(Consent.counselor_id == user.id).values(sharing_enabled=False))
    # Audio keys are destroyed and files deleted at once, before the rows go (D-42, D-45).
    session_ids = select(CheckInSession.id).where(CheckInSession.participant_id == user.id)
    for row in db.scalars(select(Answer).where(Answer.session_id.in_(session_ids), Answer.audio_path.is_not(None))):
        erase_response_audio(row)
    db.delete(user)  # database cascades remove consent, sessions, responses, results and factors
    db.commit()
    return Response(status_code=204)
