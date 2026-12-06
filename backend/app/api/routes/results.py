"""A participant's own screening report (UC-05; SFR-013 to SFR-019, SFR-033).

Questionnaire scores and AI estimates are separate blocks; there is never a combined score (D-34).
SKIPPED and INCOMPLETE carry no score; INCONCLUSIVE and UNKNOWN are never Low or "safe".
Counselor access to results comes in a later phase and will check sharing on every request.
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import participant_only
from app.api.errors import ApiError
from app.core.config import get_settings
from app.core.db import get_db
from app.models import CheckInSession, ExplanationFactor, ScreeningResult, User
from app.services.notifications import CRISIS_REASONS

router = APIRouter(prefix="/results", tags=["results"])

ATTRIBUTION = (
    "PHQ-8 and GAD-7: Kroenke, Spitzer, Williams and colleagues. PC-PTSD-5: Prins et al., National Center for PTSD."
)


def _iso(dt) -> str | None:
    return dt.isoformat() if dt else None


def _ml(r: ScreeningResult, condition: str, factors: list[ExplanationFactor]) -> dict:
    p = f"ml_{condition}"
    return {
        "level": getattr(r, f"{p}_level"),
        "confidence": getattr(r, f"{p}_confidence"),
        "reason": getattr(r, f"{p}_reason"),
        "factors": [
            {"rank": f.rank, "modality": f.modality, "label": f.feature_label}
            for f in sorted(factors, key=lambda f: f.rank)
            if f.condition == condition.upper()
        ],
    }


def result_body(db: Session, r: ScreeningResult, s: CheckInSession) -> dict:
    cfg = get_settings()
    factors = list(db.scalars(select(ExplanationFactor).where(ExplanationFactor.result_id == r.id)))
    crisis_reasons = [x for x in r.alert_reasons if x in CRISIS_REASONS]
    counselor = db.get(User, r.notified_counselor_id) if r.notified_counselor_id else None
    return {
        "resultId": str(r.id),
        "sessionId": str(s.id),
        "createdAt": _iso(r.created_at),
        "inputMode": s.input_mode,
        "disclaimer": cfg.disclaimer_text,
        "notMonitored": cfg.not_monitored_text,
        "safety": {
            "status": r.safety_status,
            "crisis": bool(crisis_reasons),
            "crisisReasons": crisis_reasons,
            "note": cfg.safety_note_text,
            "helplines": cfg.helplines,
        },
        "alertReasons": list(r.alert_reasons),
        "questionnaires": {
            "phq8": {
                "status": r.phq8_status,
                "total": r.phq8_total,
                "max": 24,
                "category": r.phq8_category,
                "positiveScreen": r.phq8_positive,
            },
            "gad7": {
                "status": r.gad7_status,
                "total": r.gad7_total,
                "max": 21,
                "category": r.gad7_category,
                "positiveScreen": r.gad7_positive,
            },
            "pcptsd5": {
                "status": r.pcptsd5_status,
                "total": r.pcptsd5_total,
                "max": 5,
                "traumaExposure": r.pcptsd5_trauma_exposure,
                "positiveScreen": r.pcptsd5_positive,
                "cutoffUsed": r.pcptsd5_cutoff_used,
                "limitation": cfg.pcptsd5_limitation_text,
            },
            "attribution": ATTRIBUTION,
        },
        "ml": {
            "label": "AI analysis of your words and voice (preliminary estimate)",
            "depression": _ml(r, "depression", factors),
            "ptsd": _ml(r, "ptsd", factors),
            "anxietyNote": "Anxiety is assessed with the GAD-7 questionnaire only in this version.",
            "textSource": r.text_source,
            "audioUsed": r.audio_used,
            "modelVersion": r.model_version,
        },
        "counselorNotification": {
            "status": r.notification_status,
            "reason": r.notification_reason,
            "counselorName": counselor.full_name if counselor else None,
            "createdAt": _iso(r.notification_created_at),
            "seenAt": _iso(r.notification_seen_at),
            "accessRevokedAt": _iso(r.notification_access_revoked_at),
        },
    }


@router.get("/{result_id}")
def get_result(result_id: uuid.UUID, user: User = Depends(participant_only), db: Session = Depends(get_db)) -> dict:
    row = db.execute(
        select(ScreeningResult, CheckInSession)
        .join(CheckInSession, CheckInSession.id == ScreeningResult.session_id)
        .where(ScreeningResult.id == result_id, CheckInSession.participant_id == user.id)
    ).first()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "Result not found.")
    return result_body(db, *row)
