"""Tables 6 and 7: screening_results and explanation_factors.

`screening_results` keeps three things strictly apart (D-34):
  1. validated questionnaire scores (PHQ-8, GAD-7, PC-PTSD-5), each with its own status;
  2. ML estimates (Depression and PTSD only, D-27), clearly prefixed `ml_`;
  3. safety and counselor-notification state (D-38 to D-46).
There is no column that combines a questionnaire score with an ML estimate, on purpose.

`session_id` is UNIQUE: a retried background job can never create a second result or a second
notification for the same check-in (idempotency, D-36).
"""

import uuid
from datetime import datetime

from sqlalchemy import REAL, Boolean, CheckConstraint, DateTime, ForeignKey, Index, SmallInteger, Text, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_col, uuid_pk
from app.models.enums import (
    AlertReason,
    AlertStatus,
    Condition,
    Confidence,
    Gad7Category,
    InconclusiveReason,
    MlLevel,
    Modality,
    NotificationReason,
    NotificationStatus,
    Phq8Category,
    QuestionnaireStatus,
    SafetyResponse,
    SafetyStatus,
    TextSource,
    check_in,
)


def _scored_rule(prefix: str, extra: str = "") -> CheckConstraint:
    """A questionnaire has a total ONLY when it is SCORED (partial answers are never scored, D-38)."""
    cols = [f"{prefix}_total", f"{prefix}_positive"] + ([f"{prefix}_category"] if extra == "category" else [])
    when_scored = " AND ".join(f"{c} IS NOT NULL" for c in cols)
    when_not = " AND ".join(f"{c} IS NULL" for c in cols)
    return CheckConstraint(
        f"({prefix}_status = 'SCORED' AND {when_scored}) OR ({prefix}_status <> 'SCORED' AND {when_not})",
        name=f"{prefix}_score_only_when_scored",
    )


_alert_values = ", ".join(f"'{r.value}'" for r in AlertReason)


class ScreeningResult(Base):
    __tablename__ = "screening_results"
    __table_args__ = (
        # Questionnaire statuses and categories
        check_in("phq8_status", QuestionnaireStatus, "phq8_status_valid"),
        check_in("phq8_category", Phq8Category, "phq8_category_valid", nullable=True),
        CheckConstraint("phq8_total BETWEEN 0 AND 24", name="phq8_total_range"),
        _scored_rule("phq8", "category"),
        check_in("gad7_status", QuestionnaireStatus, "gad7_status_valid"),
        check_in("gad7_category", Gad7Category, "gad7_category_valid", nullable=True),
        CheckConstraint("gad7_total BETWEEN 0 AND 21", name="gad7_total_range"),
        _scored_rule("gad7", "category"),
        check_in("pcptsd5_status", QuestionnaireStatus, "pcptsd5_status_valid"),
        CheckConstraint("pcptsd5_total BETWEEN 0 AND 5", name="pcptsd5_total_range"),
        _scored_rule("pcptsd5"),
        CheckConstraint(
            "pcptsd5_status <> 'SCORED' OR pcptsd5_cutoff_used IS NOT NULL", name="pcptsd5_cutoff_recorded"
        ),
        CheckConstraint(
            "pcptsd5_trauma_exposure IS DISTINCT FROM FALSE OR pcptsd5_total = 0",
            name="pcptsd5_no_exposure_scores_zero",
        ),
        # Safety (D-38, D-40): the status must match the raw response
        check_in("safety_response", SafetyResponse, "safety_response_valid"),
        check_in("safety_status", SafetyStatus, "safety_status_valid"),
        CheckConstraint(
            "(safety_response = 'YES' AND safety_status = 'YES_REPORTED') OR "
            "(safety_response = 'NO' AND safety_status = 'NO_REPORTED') OR "
            "(safety_response IN ('PREFER_NOT_TO_ANSWER', 'UNANSWERED') AND safety_status = 'UNKNOWN')",
            name="safety_status_matches_response",
        ),
        # ML estimates (D-27, D-35)
        check_in("ml_depression_level", MlLevel, "ml_depression_level_valid"),
        check_in("ml_depression_confidence", Confidence, "ml_depression_confidence_valid", nullable=True),
        check_in("ml_depression_reason", InconclusiveReason, "ml_depression_reason_valid", nullable=True),
        CheckConstraint(
            "(ml_depression_level = 'INCONCLUSIVE') = (ml_depression_reason IS NOT NULL)",
            name="ml_depression_reason_only_if_inconclusive",
        ),
        check_in("ml_ptsd_level", MlLevel, "ml_ptsd_level_valid"),
        check_in("ml_ptsd_confidence", Confidence, "ml_ptsd_confidence_valid", nullable=True),
        check_in("ml_ptsd_reason", InconclusiveReason, "ml_ptsd_reason_valid", nullable=True),
        CheckConstraint(
            "(ml_ptsd_level = 'INCONCLUSIVE') = (ml_ptsd_reason IS NOT NULL)",
            name="ml_ptsd_reason_only_if_inconclusive",
        ),
        check_in("text_source", TextSource, "text_source_valid"),
        # Alerts and notifications (D-43, D-44)
        CheckConstraint(f"alert_reasons <@ ARRAY[{_alert_values}]::text[]", name="alert_reasons_valid"),
        check_in("alert_status", AlertStatus, "alert_status_valid"),
        check_in("notification_status", NotificationStatus, "notification_status_valid"),
        check_in("notification_reason", NotificationReason, "notification_reason_valid", nullable=True),
        CheckConstraint(
            "(notification_status = 'NOT_SENT') = (notification_reason IS NOT NULL) "
            "OR notification_status = 'UNDELIVERABLE'",
            name="notification_reason_consistent",
        ),
        Index("ix_results_counselor_notifications", "notified_counselor_id", "notification_status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("checkin_sessions.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    # 1. Validated questionnaires: each processed independently (D-38)
    phq8_status: Mapped[str] = mapped_column(Text, nullable=False)
    phq8_total: Mapped[int | None] = mapped_column(SmallInteger)
    phq8_category: Mapped[str | None] = mapped_column(Text)
    phq8_positive: Mapped[bool | None] = mapped_column(Boolean)  # stored separately from category (D-39)
    gad7_status: Mapped[str] = mapped_column(Text, nullable=False)
    gad7_total: Mapped[int | None] = mapped_column(SmallInteger)
    gad7_category: Mapped[str | None] = mapped_column(Text)
    gad7_positive: Mapped[bool | None] = mapped_column(Boolean)
    pcptsd5_status: Mapped[str] = mapped_column(Text, nullable=False)
    pcptsd5_trauma_exposure: Mapped[bool | None] = mapped_column(Boolean)
    pcptsd5_total: Mapped[int | None] = mapped_column(SmallInteger)
    pcptsd5_positive: Mapped[bool | None] = mapped_column(Boolean)
    pcptsd5_cutoff_used: Mapped[int | None] = mapped_column(SmallInteger)  # configurable cut-off (D-41)

    # Safety question (D-38, D-40): voluntary, not a risk assessment
    safety_response: Mapped[str] = mapped_column(Text, nullable=False)
    safety_status: Mapped[str] = mapped_column(Text, nullable=False)

    # 2. ML estimates: preliminary, Depression and PTSD only
    ml_depression_level: Mapped[str] = mapped_column(Text, nullable=False)
    ml_depression_confidence: Mapped[str | None] = mapped_column(Text)
    ml_depression_prob: Mapped[float | None] = mapped_column(REAL)
    ml_depression_reason: Mapped[str | None] = mapped_column(Text)
    ml_ptsd_level: Mapped[str] = mapped_column(Text, nullable=False)
    ml_ptsd_confidence: Mapped[str | None] = mapped_column(Text)
    ml_ptsd_prob: Mapped[float | None] = mapped_column(REAL)
    ml_ptsd_reason: Mapped[str | None] = mapped_column(Text)
    text_source: Mapped[str] = mapped_column(Text, nullable=False)
    audio_used: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    model_version: Mapped[str] = mapped_column(Text, nullable=False)

    # 3. Safety signals, alerts and consent-gated counselor notification
    crisis_language_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    alert_reasons: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, server_default=text("'{}'"))
    alert_status: Mapped[str] = mapped_column(Text, nullable=False)
    notification_status: Mapped[str] = mapped_column(Text, nullable=False)
    notification_reason: Mapped[str | None] = mapped_column(Text)
    notified_counselor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    notification_created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notification_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notification_access_revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # D-44

    # Counselor review (D-18)
    counselor_note: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = created_at_col()


class ExplanationFactor(Base):
    __tablename__ = "explanation_factors"
    __table_args__ = (
        check_in("condition", Condition, "condition_valid"),
        check_in("modality", Modality, "modality_valid"),
        CheckConstraint("rank BETWEEN 1 AND 3", name="rank_range"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("screening_results.id", ondelete="CASCADE"), nullable=False
    )
    condition: Mapped[str] = mapped_column(Text, nullable=False)
    modality: Mapped[str] = mapped_column(Text, nullable=False)
    feature_label: Mapped[str] = mapped_column(Text, nullable=False)  # fixed plain-English phrase
    contribution_weight: Mapped[float] = mapped_column(REAL, nullable=False)
    rank: Mapped[int] = mapped_column(SmallInteger, nullable=False)
