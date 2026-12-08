"""Tables 3, 4 and 5: questions, checkin_sessions and responses.

- `questions` is one item bank for the 7 wellbeing prompts, PHQ-8, GAD-7, PC-PTSD-5 and the
  safety question. `instrument` and `answer_type` say how each item is answered (D-31, D-34).
- `checkin_sessions` is one sitting. It is also the permanent record of the background job's
  progress: status, Celery task id, attempts and error code live here, not in Redis (D-36).
- `responses` stores one answer per item. Typed text and the voice transcript are kept in
  separate columns so the system knows where its text came from (D-35). There is deliberately
  NO encryption-key column: audio keys live only in the RAM keystore (D-45).
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    REAL,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_col, uuid_pk
from app.models.enums import AnswerType, InputMode, Instrument, SessionErrorCode, SessionStatus, check_in


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        check_in("instrument", Instrument, "instrument_valid"),
        check_in("answer_type", AnswerType, "answer_type_valid"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    instrument: Mapped[str] = mapped_column(Text, nullable=False)
    item_code: Mapped[str] = mapped_column(
        Text, nullable=False, unique=True
    )  # WB1, PHQ8_1, GAD7_1, PCPTSD5_EXPOSURE, SAFETY_1
    answer_type: Mapped[str] = mapped_column(Text, nullable=False)
    allows_text: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    allows_voice: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    domain: Mapped[str | None] = mapped_column(Text)
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)  # validated items: exact published wording
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")


class CheckInSession(Base):
    __tablename__ = "checkin_sessions"
    __table_args__ = (
        check_in("input_mode", InputMode, "input_mode_valid"),
        check_in("status", SessionStatus, "status_valid"),
        check_in("error_code", SessionErrorCode, "error_code_valid", nullable=True),
        Index("ix_sessions_participant", "participant_id", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    participant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    input_mode: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    task_id: Mapped[str | None] = mapped_column(Text)  # latest Celery task id
    attempts: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0")
    error_code: Mapped[str | None] = mapped_column(Text)
    # Questionnaires the participant chose to skip as a whole (D-38): PHQ8, GAD7, PCPTSD5, SAFETY.
    skipped_sections: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, server_default=text("'{}'"))
    created_at: Mapped[datetime] = created_at_col()
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # starts the 24 h audio clock


class Response(Base):
    __tablename__ = "responses"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uq_responses_session_question"),
        # Partial index: lets the hourly cleanup find audio that still exists, quickly.
        Index("ix_responses_audio_pending", "created_at", postgresql_where=text("audio_path IS NOT NULL")),
        # Mod-II values stay in range; features exist only for a recording that passed the quality rules (D-54).
        CheckConstraint(
            "audio_quality IS NULL OR (audio_quality >= 0 AND audio_quality <= 1)", name="audio_quality_range"
        ),
        CheckConstraint("audio_speech_s IS NULL OR audio_speech_s >= 0", name="audio_speech_nonneg"),
        CheckConstraint("audio_features IS NULL OR audio_valid IS TRUE", name="audio_features_need_valid"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("checkin_sessions.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("questions.id"), nullable=False)
    answer_value: Mapped[int | None] = mapped_column(SmallInteger)  # selected option (see answer_type)
    answer_text: Mapped[str | None] = mapped_column(Text)  # optional typed text, max 400 words (API checks)
    transcript_text: Mapped[str | None] = mapped_column(Text)  # Whisper transcript, English
    audio_path: Mapped[str | None] = mapped_column(Text)  # encrypted file; NULL after erasure
    audio_duration_s: Mapped[float | None] = mapped_column(REAL)
    audio_deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Mod-II (D-54): numbers only, never audio. Kept under consent, deleted with the account.
    audio_quality: Mapped[float | None] = mapped_column(REAL)  # quality score Q, 0 to 1
    audio_speech_s: Mapped[float | None] = mapped_column(REAL)  # seconds of detected speech
    audio_valid: Mapped[bool | None] = mapped_column(Boolean)  # Q >= 0.45 and speech >= 5 s
    audio_features: Mapped[dict | None] = mapped_column(JSONB)  # eGeMAPS, spectral and pause features
    created_at: Mapped[datetime] = created_at_col()
