"""Check-in capture, submit and status (UC-04, UC-11; SFR-007 to SFR-012, SFR-027 to SFR-031).

Answers are saved item by item while the session is IN_PROGRESS. Submit validates quickly,
sets SUBMITTED and enqueues the screening job after the commit, then returns 202 (D-30, D-36).
A crisis answer or crisis words return `crisis: true` at once, whatever the sharing setting (D-43).
"""

import io
import uuid
import wave
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from pydantic import Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import participant_only
from app.api.errors import ApiError
from app.api.schemas import CamelModel
from app.core.db import get_db
from app.models import CheckInSession, Consent, Question, User
from app.models import Response as Answer
from app.models.enums import AnswerType, InputMode, Instrument, SessionErrorCode, SessionStatus
from app.seed.instruments import (
    ATTRIBUTION,
    FREQUENCY_4_LABELS,
    FREQUENCY_5_LABELS,
    STEMS,
    YES_NO_DECLINE_LABELS,
    YES_NO_LABELS,
)
from app.services import audio_crypto
from app.services.audio_erasure import erase_response_audio
from app.services.crisis import has_crisis_language
from app.services.scoring import PCPTSD5_CODES, PCPTSD5_EXPOSURE, SAFETY_CODE
from app.worker.dispatch import enqueue_screening

router = APIRouter(prefix="/checkins", tags=["checkins"])

SKIPPABLE = {Instrument.PHQ8, Instrument.GAD7, Instrument.PCPTSD5, Instrument.SAFETY}
MAX_VALUE = {
    AnswerType.FREQUENCY_5: 4,
    AnswerType.FREQUENCY_4: 3,
    AnswerType.YES_NO: 1,
    AnswerType.YES_NO_DECLINE: 2,
}
OPTIONS = {
    AnswerType.FREQUENCY_5: FREQUENCY_5_LABELS,
    AnswerType.FREQUENCY_4: FREQUENCY_4_LABELS,
    AnswerType.YES_NO: YES_NO_LABELS,
    AnswerType.YES_NO_DECLINE: YES_NO_DECLINE_LABELS,
}
MAX_WORDS = 400
AUDIO_MIN_S, AUDIO_MAX_S, AUDIO_MAX_BYTES = 5.0, 120.0, 10 * 1024 * 1024
AUDIO_TYPES = ("audio/webm", "audio/wav", "audio/x-wav", "audio/wave")


# ---------- schemas ----------


class StartIn(CamelModel):
    input_mode: Literal["VOICE", "TEXT"]


class AnswerItem(CamelModel):
    item_code: str = Field(max_length=40)
    value: int


class AnswersIn(CamelModel):
    answers: list[AnswerItem] = Field(min_length=1, max_length=40)


class SkipIn(CamelModel):
    skipped: bool


class TextIn(CamelModel):
    text: str = Field(max_length=6000)


# ---------- helpers ----------


def _questions(db: Session) -> dict[str, Question]:
    rows = db.scalars(select(Question).where(Question.is_active).order_by(Question.display_order))
    return {q.item_code: q for q in rows}


def _session(db: Session, session_id: uuid.UUID, user: User, lock: bool = False) -> CheckInSession:
    q = select(CheckInSession).where(CheckInSession.id == session_id, CheckInSession.participant_id == user.id)
    s = db.scalar(q.with_for_update() if lock else q)
    if s is None:  # also covers other people's sessions, without saying they exist
        raise ApiError(404, "NOT_FOUND", "Check-in not found.")
    return s


def _editable(db: Session, session_id: uuid.UUID, user: User) -> CheckInSession:
    s = _session(db, session_id, user, lock=True)
    if s.status != SessionStatus.IN_PROGRESS:
        raise ApiError(409, "SESSION_LOCKED", "This check-in was already submitted or cancelled.")
    return s


def _answers(db: Session, session_id: uuid.UUID) -> dict[uuid.UUID, Answer]:
    return {a.question_id: a for a in db.scalars(select(Answer).where(Answer.session_id == session_id))}


def _upsert(db: Session, session_id: uuid.UUID, question: Question, existing: dict) -> Answer:
    row = existing.get(question.id)
    if row is None:
        row = Answer(session_id=session_id, question_id=question.id)
        db.add(row)
        existing[question.id] = row
    return row


def _require_consent(db: Session, user: User) -> None:
    granted = db.scalar(select(Consent.is_granted).where(Consent.participant_id == user.id))
    if not granted:
        raise ApiError(403, "CONSENT_REQUIRED", "Please accept the screening notice in Privacy first.")


def _sections(qs: dict[str, Question]) -> list[dict]:
    sections: dict[str, dict] = {}
    for q in qs.values():
        sec = sections.setdefault(
            q.instrument,
            {
                "instrument": q.instrument,
                "stem": STEMS.get(q.instrument),
                "skippable": q.instrument in SKIPPABLE,
                "options": [{"value": i, "label": label} for i, label in enumerate(OPTIONS[q.answer_type])],
                "attribution": ATTRIBUTION.get(q.instrument),
                "items": [],
            },
        )
        sec["items"].append(
            {
                "itemCode": q.item_code,
                "prompt": q.prompt_text,
                "answerType": q.answer_type,
                "allowsText": q.allows_text,
                "allowsVoice": q.allows_voice,
                "domain": q.domain,
            }
        )
    return list(sections.values())


def _state(db: Session, s: CheckInSession) -> dict:
    by_id = {q.id: q.item_code for q in _questions(db).values()}
    answers, texts, audio = {}, {}, {}
    for a in _answers(db, s.id).values():
        code = by_id.get(a.question_id)
        if code is None:
            continue
        if a.answer_value is not None:
            answers[code] = a.answer_value
        if a.answer_text:
            texts[code] = a.answer_text
        if a.audio_path:
            audio[code] = a.audio_duration_s
    return {
        "sessionId": str(s.id),
        "status": s.status,
        "inputMode": s.input_mode,
        "skipped": list(s.skipped_sections),
        "answers": answers,
        "texts": texts,
        "audio": audio,
    }


def _wav_duration(head: bytes) -> float | None:
    try:
        with wave.open(io.BytesIO(head)) as w:
            return w.getnframes() / float(w.getframerate())
    except (wave.Error, EOFError, ZeroDivisionError):
        return None


# ---------- routes ----------


@router.post("", status_code=201)
def start(body: StartIn, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> dict:
    _require_consent(db, user)
    s = CheckInSession(participant_id=user.id, input_mode=body.input_mode, status=SessionStatus.IN_PROGRESS)
    db.add(s)
    db.commit()
    return {
        "sessionId": str(s.id),
        "status": s.status,
        "inputMode": s.input_mode,
        "sections": _sections(_questions(db)),
    }


@router.get("/{session_id}")
def get_checkin(session_id: uuid.UUID, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> dict:
    s = _session(db, session_id, user)
    return {**_state(db, s), "sections": _sections(_questions(db))}


@router.put("/{session_id}/answers")
def save_answers(
    session_id: uuid.UUID, body: AnswersIn, user: User = Depends(participant_only), db: Session = Depends(get_db)
) -> dict:
    s = _editable(db, session_id, user)
    qs = _questions(db)
    existing = _answers(db, s.id)
    incoming = {a.item_code: a.value for a in body.answers}
    for code, value in incoming.items():
        q = qs.get(code)
        if q is None:
            raise ApiError(422, "INVALID_VALUE", f"Unknown item {code}.")
        if not 0 <= value <= MAX_VALUE[q.answer_type]:
            raise ApiError(422, "INVALID_VALUE", f"Value out of range for {code}.")

    # PC-PTSD-5: with exposure "No", the five items are not asked and must not be sent (D-41).
    exposure = incoming.get(PCPTSD5_EXPOSURE)
    if exposure is None and qs[PCPTSD5_EXPOSURE].id in existing:
        exposure = existing[qs[PCPTSD5_EXPOSURE].id].answer_value
    if exposure == 0 and any(c in incoming for c in PCPTSD5_CODES):
        raise ApiError(422, "INVALID_VALUE", "These questions are not asked when the first answer is No.")

    for code, value in incoming.items():
        q = qs[code]
        _upsert(db, s.id, q, existing).answer_value = value
        if q.instrument in s.skipped_sections:  # answering a skipped questionnaire un-skips it
            s.skipped_sections = [x for x in s.skipped_sections if x != q.instrument]
    if exposure == 0:
        symptom_ids = [qs[c].id for c in PCPTSD5_CODES]
        db.execute(delete(Answer).where(Answer.session_id == s.id, Answer.question_id.in_(symptom_ids)))
    db.commit()
    return {"saved": len(incoming), "crisis": incoming.get(SAFETY_CODE) == 1}


@router.put("/{session_id}/sections/{instrument}/skip")
def skip_section(
    session_id: uuid.UUID,
    instrument: str,
    body: SkipIn,
    user: User = Depends(participant_only),
    db: Session = Depends(get_db),
) -> dict:
    if instrument not in SKIPPABLE:
        raise ApiError(422, "NOT_SKIPPABLE", "The wellbeing prompts cannot be skipped.")
    s = _editable(db, session_id, user)
    others = [x for x in s.skipped_sections if x != instrument]
    s.skipped_sections = others + [instrument] if body.skipped else others
    if body.skipped:  # a skipped questionnaire keeps no partial answers (D-38)
        ids = [q.id for q in _questions(db).values() if q.instrument == instrument]
        db.execute(delete(Answer).where(Answer.session_id == s.id, Answer.question_id.in_(ids)))
    db.commit()
    return {"skipped": list(s.skipped_sections)}


@router.put("/{session_id}/texts/{item_code}")
def save_text(
    session_id: uuid.UUID,
    item_code: str,
    body: TextIn,
    user: User = Depends(participant_only),
    db: Session = Depends(get_db),
) -> dict:
    s = _editable(db, session_id, user)
    q = _questions(db).get(item_code)
    if q is None or not q.allows_text:
        raise ApiError(422, "INVALID_VALUE", "Typed answers are only for the wellbeing prompts.")
    text = body.text.strip()
    if len(text.split()) > MAX_WORDS:
        raise ApiError(422, "TEXT_TOO_LONG", f"Please keep your answer to {MAX_WORDS} words or fewer.")
    _upsert(db, s.id, q, _answers(db, s.id)).answer_text = text or None
    db.commit()
    return {"saved": True, "crisis": has_crisis_language(text)}


@router.post("/{session_id}/audio/{item_code}", status_code=201)
def upload_audio(
    session_id: uuid.UUID,
    item_code: str,
    file: UploadFile = File(...),
    duration_s: float | None = Form(None, alias="durationS"),
    user: User = Depends(participant_only),
    db: Session = Depends(get_db),
) -> dict:
    s = _editable(db, session_id, user)
    if s.input_mode != InputMode.VOICE:
        raise ApiError(409, "NOT_VOICE_MODE", "Voice answers are only available in a voice check-in.")
    q = _questions(db).get(item_code)
    if q is None or not q.allows_voice:
        raise ApiError(422, "INVALID_VALUE", "Voice answers are only for the wellbeing prompts.")
    ctype = (file.content_type or "").split(";")[0].strip().lower()
    if ctype not in AUDIO_TYPES:
        raise ApiError(422, "AUDIO_BAD_TYPE", "Please record in WebM or WAV format.")

    head = file.file.read(64 * 1024)
    if ctype != "audio/webm":  # WAV carries its own length; trust the header over the browser
        duration_s = _wav_duration(head)
    # WebM length is reported by the recorder; the audio pipeline re-checks it (D-51).
    if duration_s is None:
        raise ApiError(422, "AUDIO_BAD_TYPE", "We couldn't read the length of this recording.")
    if duration_s < AUDIO_MIN_S:
        raise ApiError(422, "AUDIO_TOO_SHORT", "Recordings must be at least 5 seconds long.")
    if duration_s > AUDIO_MAX_S:
        raise ApiError(422, "AUDIO_TOO_LONG", "Recordings can be at most 2 minutes long.")

    row = _upsert(db, s.id, q, _answers(db, s.id))
    db.flush()  # gives the response its id, which names the key
    erase_response_audio(row)  # a re-recording replaces the old clip; its key is destroyed first

    def chunks():
        yield head
        while chunk := file.file.read(64 * 1024):
            yield chunk

    try:
        path, _ = audio_crypto.encrypt_stream(row.id, chunks(), AUDIO_MAX_BYTES)
    except audio_crypto.AudioTooLarge:
        db.commit()
        raise ApiError(422, "AUDIO_TOO_LARGE", "Recordings can be at most 10 MB.") from None
    except audio_crypto.AudioStorageError:
        db.rollback()
        raise ApiError(503, "STORAGE_ERROR", "Voice answers can't be saved right now. Please type instead.") from None
    row.audio_path, row.audio_duration_s, row.audio_deleted_at = path, round(duration_s, 2), None
    db.commit()
    return {"saved": True, "durationS": row.audio_duration_s}


@router.delete("/{session_id}/audio/{item_code}", status_code=204)
def delete_audio(
    session_id: uuid.UUID, item_code: str, user: User = Depends(participant_only), db: Session = Depends(get_db)
) -> Response:
    s = _editable(db, session_id, user)
    q = _questions(db).get(item_code)
    row = _answers(db, s.id).get(q.id) if q else None
    if row is not None:
        erase_response_audio(row)
        row.audio_duration_s = None
        db.commit()
    return Response(status_code=204)


@router.patch("/{session_id}/submit", status_code=202)
def submit(session_id: uuid.UUID, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> dict:
    s = _session(db, session_id, user, lock=True)
    if s.status != SessionStatus.IN_PROGRESS:
        raise ApiError(409, "ALREADY_SUBMITTED", "This check-in was already submitted.")
    _require_consent(db, user)
    qs = _questions(db)
    state = _state(db, s)
    answered, skipped = state["answers"], set(s.skipped_sections)

    missing = [c for c, q in qs.items() if q.instrument == Instrument.WELLBEING and c not in answered]
    if missing:
        raise ApiError(422, "INCOMPLETE_CHECKIN", "Please answer every wellbeing prompt first.", missing=missing)

    warnings = []
    for inst in ("PHQ8", "GAD7", "PCPTSD5"):
        codes = [c for c, q in qs.items() if q.instrument == inst]
        if inst == "PCPTSD5" and answered.get(PCPTSD5_EXPOSURE) == 0:
            codes = [PCPTSD5_EXPOSURE]
        given = [c for c in codes if c in answered]
        if inst in skipped:
            continue
        if not given:
            warnings.append(f"{inst}_NOT_STARTED")
        elif len(given) < len(codes):
            warnings.append(f"{inst}_INCOMPLETE")
    if SAFETY_CODE not in answered:
        warnings.append("SAFETY_UNANSWERED")

    s.status, s.submitted_at = SessionStatus.SUBMITTED, datetime.now(UTC)
    db.commit()
    enqueue_screening(db, s.id)  # after the commit, so the worker always sees the saved answers
    return {"sessionId": str(s.id), "status": SessionStatus.SUBMITTED, "warnings": warnings}


@router.get("/{session_id}/status")
def status(session_id: uuid.UUID, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> dict:
    from app.models import ScreeningResult

    s = _session(db, session_id, user)
    result_id = db.scalar(select(ScreeningResult.id).where(ScreeningResult.session_id == s.id))
    return {
        "status": s.status,
        "resultId": str(result_id) if result_id else None,
        "errorCode": s.error_code,
        "attempts": s.attempts,
    }


@router.post("/{session_id}/retry", status_code=202)
def retry(session_id: uuid.UUID, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> dict:
    s = _session(db, session_id, user, lock=True)
    if s.status != SessionStatus.FAILED:
        raise ApiError(409, "NOT_FAILED", "Only a check-in that failed can be retried.")
    if s.error_code == SessionErrorCode.AUDIO_KEY_LOST:
        raise ApiError(
            409, "AUDIO_KEY_LOST", "Your recordings were lost when the server restarted. Please start a new check-in."
        )
    s.status, s.error_code, s.submitted_at = SessionStatus.SUBMITTED, None, datetime.now(UTC)
    db.commit()
    enqueue_screening(db, s.id)
    return {"status": SessionStatus.SUBMITTED}


@router.post("/{session_id}/cancel", status_code=204)
def cancel(session_id: uuid.UUID, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> Response:
    s = _editable(db, session_id, user)
    for row in _answers(db, s.id).values():  # audio is erased at once on cancel (03 §8.3)
        erase_response_audio(row)
    s.status, s.finished_at = SessionStatus.CANCELLED, datetime.now(UTC)
    db.commit()
    return Response(status_code=204)
