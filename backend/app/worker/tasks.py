"""Celery tasks.

Phase 1 has only plumbing: a ping task that proves the worker can reach PostgreSQL, and the
cleanup task registered with Beat. The real `screening.screen_session` task (Phase 2) and the
audio erasure logic (Phase 3) are added later, following 03_ARCHITECTURE_AND_DESIGN.md §6 and §8.3.
"""

import logging

from sqlalchemy import text

from app.core.db import SessionLocal
from app.worker.celery_app import celery_app

log = logging.getLogger(__name__)


@celery_app.task(name="system.ping")
def ping() -> dict:
    """Smoke test: the worker can import the app and query the database."""
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"worker": "ok", "database": "ok"}


@celery_app.task(name="cleanup.delete_expired_audio")
def delete_expired_audio() -> int:
    """Hourly job (D-36, D-45). Phase 3 implements cryptographic erasure here:
    destroy the per-file key in the RAM keystore, delete the encrypted file, set
    responses.audio_path = NULL and audio_deleted_at = now(). Returns the number erased."""
    log.info("cleanup.delete_expired_audio: not implemented until Phase 3")
    return 0
