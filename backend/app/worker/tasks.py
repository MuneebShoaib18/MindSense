"""Celery tasks: the screening pipeline and the hourly audio erasure (03 §8.1, §8.3; D-36).

Messages carry session ids only. Status lives in PostgreSQL. Logs contain ids and counts only,
never answers, transcripts or audio.
"""

import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models import CheckInSession, Question, Response, ScreeningResult
from app.models.enums import (
    AlertReason,
    InconclusiveReason,
    InputMode,
    MlLevel,
    SessionErrorCode,
    SessionStatus,
)
from app.services import audio_crypto, audio_intel, stt
from app.services import scoring as sc
from app.services.audio_erasure import erase_response_audio
from app.services.crisis import has_crisis_language
from app.services.notifications import decide
from app.services.text_prep import check_sufficiency
from app.worker.celery_app import celery_app

log = logging.getLogger(__name__)

# Until a validated model is deployed (Gate G1, D-28), every AI estimate is INCONCLUSIVE with an
# honest reason. Never Low (D-35, D-51).
ML_MODEL_VERSION = "none (models not yet trained: Gate G1)"
MAX_RETRIES = 3


class AudioKeyLost(Exception):
    """A recording's key is gone (RAM keystore lost on restart, D-45): the participant re-records."""


@celery_app.task(name="system.ping")
def ping() -> dict:
    """Smoke test: the worker can import the app and query the database."""
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"worker": "ok", "database": "ok"}


def _claim(db, session_id: uuid.UUID) -> CheckInSession | None:
    """Idempotency guard (03 §8.1 a): only SUBMITTED or PROCESSING sessions are worked on."""
    s = db.scalar(select(CheckInSession).where(CheckInSession.id == session_id).with_for_update())
    if s is None or s.status not in (SessionStatus.SUBMITTED, SessionStatus.PROCESSING):
        return None
    s.status = SessionStatus.PROCESSING
    s.attempts += 1
    s.processing_started_at = datetime.now(UTC)
    db.commit()
    return s


def _fail(session_id: uuid.UUID, code: SessionErrorCode) -> None:
    with SessionLocal() as db:
        s = db.get(CheckInSession, session_id, with_for_update=True)
        if s and s.status in (SessionStatus.SUBMITTED, SessionStatus.PROCESSING):
            s.status, s.error_code, s.finished_at = SessionStatus.FAILED, code, datetime.now(UTC)
            db.commit()
    log.warning("session %s failed: %s", session_id, code)


def analyze_recordings(rows) -> None:
    """Mod-I and Mod-II for each recording: transcript (D-52) and audio quality and features (D-54).
    Each recording is decrypted once, only in memory, for the length of one loop step. A retry
    skips work already done. If a model or library is missing the check-in still completes: the
    questionnaire scores do not depend on it."""
    cfg = get_settings()
    stt_ok, audio_ok = True, cfg.audio_analysis_enabled
    for r, _, _ in rows:
        if not r.audio_path:
            continue
        need_stt = stt_ok and r.transcript_text is None
        need_audio = audio_ok and r.audio_quality is None
        if not (need_stt or need_audio):
            continue
        audio = audio_crypto.decrypt(r.id, r.audio_path)
        if need_stt:
            try:
                r.transcript_text = stt.transcribe(audio)
            except stt.SttUnavailable as exc:
                log.warning("speech to text unavailable: %s", exc)
                stt_ok = False
        if need_audio:
            try:
                a = audio_intel.analyze(audio, cfg.audio_q_min, cfg.audio_min_speech_s)
                r.audio_quality, r.audio_speech_s, r.audio_valid = a.quality, a.speech_s, a.valid
                r.audio_features = a.features or None
            except audio_intel.AudioUnavailable as exc:
                log.warning("audio analysis unavailable: %s", exc)  # never logs audio or content
                if "decoded" not in str(exc):
                    audio_ok = False
        del audio


def build_result(db, s: CheckInSession) -> dict:
    """Steps b to g: everything that goes into the screening_results row."""
    cfg = get_settings()
    rows = db.execute(
        select(Response, Question.item_code, Question.instrument)
        .join(Question, Question.id == Response.question_id)
        .where(Response.session_id == s.id)
    ).all()
    answers = {code: r.answer_value for r, code, _ in rows if r.answer_value is not None}
    skipped = set(s.skipped_sections)

    # Recordings must still be decryptable; a lost key fails the session (D-45).
    if s.input_mode == InputMode.VOICE:
        for r, _, _ in rows:
            if r.audio_path and not audio_crypto.has_key(r.id):
                raise AudioKeyLost

    # b. Questionnaires, each independently (D-38), and the safety status (D-40)
    phq8 = sc.score_phq8(answers, "PHQ8" in skipped, cfg.phq8_positive_cutoff)
    gad7 = sc.score_gad7(answers, "GAD7" in skipped, cfg.gad7_positive_cutoff)
    ptsd = sc.score_pcptsd5(answers, "PCPTSD5" in skipped, cfg.pcptsd5_cutoff)
    safety_response, safety_status = sc.safety(answers if "SAFETY" not in skipped else {})

    # c and d. Mod-I and Mod-II: transcripts, audio quality and features (03 §8.1 c, d);
    # crisis lexicon on all text; sufficiency rule
    if s.input_mode == InputMode.VOICE:
        analyze_recordings(rows)
    typed = [r.answer_text for r, _, _ in rows if r.answer_text]
    transcripts = [r.transcript_text for r, _, _ in rows if r.transcript_text]
    crisis_language = any(has_crisis_language(t) for t in typed + transcripts)
    suff = check_sufficiency(typed, transcripts, cfg.nlp_min_words)
    source = suff.source

    # d to f. AI estimates: no validated text or audio model yet (Gate G1). Audio features are stored
    # for the Phase 5 and 6 models but do not change any result yet. Too little text is INSUFFICIENT_TEXT;
    # enough text is MODEL_UNAVAILABLE. Never Low (D-35, D-51).
    ml_reason = InconclusiveReason.MODEL_UNAVAILABLE if suff.sufficient else InconclusiveReason.INSUFFICIENT_TEXT

    # g. Alert reasons (always computed) and the consent-gated notification decision (D-43)
    reasons = []
    if safety_response == "YES":
        reasons.append(AlertReason.SAFETY_QUESTION_YES)
    if crisis_language:
        reasons.append(AlertReason.CRISIS_LANGUAGE)
    if phq8.positive:
        reasons.append(AlertReason.PHQ8_POSITIVE)
    if gad7.positive:
        reasons.append(AlertReason.GAD7_POSITIVE)
    if ptsd.positive:
        reasons.append(AlertReason.PCPTSD5_POSITIVE)
    decision = decide(db, s.participant_id, reasons)

    return dict(
        session_id=s.id,
        phq8_status=phq8.status,
        phq8_total=phq8.total,
        phq8_category=phq8.category,
        phq8_positive=phq8.positive,
        gad7_status=gad7.status,
        gad7_total=gad7.total,
        gad7_category=gad7.category,
        gad7_positive=gad7.positive,
        pcptsd5_status=ptsd.status,
        pcptsd5_trauma_exposure=ptsd.trauma_exposure,
        pcptsd5_total=ptsd.total,
        pcptsd5_positive=ptsd.positive,
        pcptsd5_cutoff_used=ptsd.cutoff_used,
        safety_response=safety_response,
        safety_status=safety_status,
        ml_depression_level=MlLevel.INCONCLUSIVE,
        ml_depression_reason=ml_reason,
        ml_ptsd_level=MlLevel.INCONCLUSIVE,
        ml_ptsd_reason=ml_reason,
        text_source=source,
        audio_used=False,
        model_version=ML_MODEL_VERSION,
        crisis_language_flag=crisis_language,
        alert_reasons=[str(r) for r in reasons],
        alert_status=decision.alert_status,
        notification_status=decision.status,
        notification_reason=decision.reason,
        notified_counselor_id=decision.counselor_id,
        notification_created_at=datetime.now(UTC) if decision.counselor_id else None,
    )


@celery_app.task(
    name="screening.screen_session",
    bind=True,
    max_retries=MAX_RETRIES,
    soft_time_limit=240,
    time_limit=300,
)
def screen_session(self, session_id: str) -> str:
    sid = uuid.UUID(session_id)
    try:
        with SessionLocal() as db:
            s = _claim(db, sid)
            if s is None:
                return "skipped"
            values = build_result(db, s)
            # h. One transaction: the unique session_id means a retry can never add a second
            # result or a second notification.
            db.execute(insert(ScreeningResult).values(**values).on_conflict_do_nothing(index_elements=["session_id"]))
            s.status, s.finished_at, s.error_code = SessionStatus.COMPLETED, datetime.now(UTC), None
            db.commit()
            log.info("session %s completed", sid)
            return "completed"
    except AudioKeyLost:
        _fail(sid, SessionErrorCode.AUDIO_KEY_LOST)
        return "failed"
    except OperationalError as exc:  # database briefly unavailable: transient
        if self.request.retries < MAX_RETRIES:
            raise self.retry(exc=exc, countdown=2 ** (self.request.retries + 1)) from exc
        _fail(sid, SessionErrorCode.STORAGE_ERROR)
        return "failed"
    except Exception:
        log.exception("session %s: unexpected error", sid)
        _fail(sid, SessionErrorCode.MODEL_ERROR)
        return "failed"


@celery_app.task(name="cleanup.delete_expired_audio")
def delete_expired_audio() -> int:
    """Hourly cryptographic erasure (03 §8.3). Erases audio at the earliest of:
    24 h after the session finished; at once for cancelled sessions; 24 h after upload when the
    session was never submitted. Idempotent. Returns the number of recordings erased."""
    cutoff = datetime.now(UTC) - timedelta(hours=get_settings().audio_retention_hours)
    erased = 0
    with SessionLocal() as db:
        due = db.scalars(
            select(Response)
            .join(CheckInSession, CheckInSession.id == Response.session_id)
            .where(
                Response.audio_path.is_not(None),
                or_(
                    CheckInSession.status == SessionStatus.CANCELLED,
                    CheckInSession.finished_at < cutoff,
                    (CheckInSession.status == SessionStatus.IN_PROGRESS) & (Response.created_at < cutoff),
                ),
            )
        )
        for row in due:
            erased += erase_response_audio(row)
        db.commit()
    log.info("cleanup.delete_expired_audio: erased %d recordings", erased)
    return erased
