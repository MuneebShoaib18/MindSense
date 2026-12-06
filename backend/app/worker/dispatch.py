"""Putting a submitted check-in on the job queue, always AFTER the database commit (D-36)."""

import logging
import uuid

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import CheckInSession
from app.models.enums import SessionErrorCode, SessionStatus

log = logging.getLogger(__name__)


def enqueue_screening(db: Session, session_id: uuid.UUID) -> None:
    from app.worker.tasks import screen_session  # imported here to keep the API start-up light

    try:
        task = screen_session.delay(str(session_id))  # the message carries the id only
    except Exception:
        log.exception("Could not enqueue session %s", session_id)
        db.execute(
            update(CheckInSession)
            .where(CheckInSession.id == session_id, CheckInSession.status == SessionStatus.SUBMITTED)
            .values(status=SessionStatus.FAILED, error_code=SessionErrorCode.QUEUE_UNAVAILABLE)
        )
        db.commit()
        return
    # Only the task id is written here; the worker may already have changed the status.
    db.execute(update(CheckInSession).where(CheckInSession.id == session_id).values(task_id=task.id))
    db.commit()
