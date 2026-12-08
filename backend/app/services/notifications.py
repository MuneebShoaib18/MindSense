"""Counselor-notification state changes caused by account and privacy actions (D-43, D-44).

`decide` is used once per result by the screening job; the other functions apply the D-44 rules
when privacy settings or accounts change. Nothing here commits; callers do.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import CheckInSession, Consent, ScreeningResult, User
from app.models.enums import AccountStatus, AlertReason, AlertStatus, NotificationReason, NotificationStatus

_SEEN_STATES = (NotificationStatus.SEEN, NotificationStatus.REVIEWED)


def _participant_results(participant_id: uuid.UUID):
    return select(CheckInSession.id).where(CheckInSession.participant_id == participant_id)


def revoke_counselor_access(db: Session, participant_id: uuid.UUID, counselor_id: uuid.UUID) -> None:
    """The "sharing off" rules (D-44), also used when consent is withdrawn or another counselor is linked.

    - Unseen items (AWAITING_COUNSELOR) become WITHDRAWN. This is final: they are never resent.
    - Items already seen cannot be recalled; they keep their status and get an access-revoked time.
    """
    now = datetime.now(UTC)
    scope = (
        ScreeningResult.session_id.in_(_participant_results(participant_id)),
        ScreeningResult.notified_counselor_id == counselor_id,
    )
    db.execute(
        update(ScreeningResult)
        .where(*scope, ScreeningResult.notification_status == NotificationStatus.AWAITING_COUNSELOR)
        .values(notification_status=NotificationStatus.WITHDRAWN, notification_reason=None)
        .execution_options(synchronize_session=False)
    )
    db.execute(
        update(ScreeningResult)
        .where(
            *scope,
            ScreeningResult.notification_status.in_(_SEEN_STATES),
            ScreeningResult.notification_access_revoked_at.is_(None),
        )
        .values(notification_access_revoked_at=now)
        .execution_options(synchronize_session=False)
    )


def mark_undeliverable_for_counselor(db: Session, counselor_id: uuid.UUID) -> None:
    """A deactivated or deleted counselor can no longer see items: unseen ones become UNDELIVERABLE."""
    db.execute(
        update(ScreeningResult)
        .where(
            ScreeningResult.notified_counselor_id == counselor_id,
            ScreeningResult.notification_status == NotificationStatus.AWAITING_COUNSELOR,
        )
        .values(
            notification_status=NotificationStatus.UNDELIVERABLE,
            notification_reason=NotificationReason.COUNSELOR_UNAVAILABLE,
        )
        .execution_options(synchronize_session=False)
    )


# ---- Creating a notification: done once, by the screening job (D-43) ----

CRISIS_REASONS = (AlertReason.SAFETY_QUESTION_YES, AlertReason.CRISIS_LANGUAGE)


@dataclass(frozen=True)
class NotificationDecision:
    status: str
    reason: str | None = None
    counselor_id: uuid.UUID | None = None
    alert_status: str = AlertStatus.NONE


def decide(db: Session, participant_id: uuid.UUID, alert_reasons: list[str]) -> NotificationDecision:
    """NotificationService.decide (03 §8.2). There is no path that skips the sharing check."""
    if not alert_reasons:
        return NotificationDecision(NotificationStatus.NOT_REQUIRED)
    consent = db.scalar(select(Consent).where(Consent.participant_id == participant_id))
    if consent is None or not consent.is_granted or not consent.sharing_enabled:
        return NotificationDecision(NotificationStatus.NOT_SENT, NotificationReason.SHARING_OFF)
    if consent.counselor_id is None:
        return NotificationDecision(NotificationStatus.NOT_SENT, NotificationReason.NO_COUNSELOR_LINKED)
    counselor = db.get(User, consent.counselor_id)
    if counselor is None or counselor.status != AccountStatus.ACTIVE:
        return NotificationDecision(NotificationStatus.NOT_SENT, NotificationReason.COUNSELOR_UNAVAILABLE)
    return NotificationDecision(NotificationStatus.AWAITING_COUNSELOR, None, consent.counselor_id, AlertStatus.PENDING)
