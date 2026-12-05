"""Counselor-notification state changes caused by account and privacy actions (D-43, D-44).

Phase 2 only needs the rules that *change existing* notifications; creating notifications
belongs to the screening pipeline (Phase 3). Every function here only updates rows; callers commit.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import CheckInSession, ScreeningResult
from app.models.enums import NotificationReason, NotificationStatus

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
