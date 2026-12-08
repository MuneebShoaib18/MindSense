"""Allowed values for every status-like column.

Each enum is the single source of truth: the database CHECK constraints are generated from
these classes (see `check_in`), so Python code and PostgreSQL can never disagree.
"""

from enum import StrEnum

from sqlalchemy import CheckConstraint


class Role(StrEnum):
    PARTICIPANT = "PARTICIPANT"
    COUNSELOR = "COUNSELOR"
    ADMIN = "ADMIN"


class AccountStatus(StrEnum):
    ACTIVE = "ACTIVE"
    PENDING = "PENDING"  # counselor waiting for admin approval
    DEACTIVATED = "DEACTIVATED"


class Instrument(StrEnum):
    WELLBEING = "WELLBEING"  # 7 prompts, never clinically scored (D-31)
    PHQ8 = "PHQ8"
    GAD7 = "GAD7"
    PCPTSD5 = "PCPTSD5"
    SAFETY = "SAFETY"


class AnswerType(StrEnum):
    FREQUENCY_5 = "FREQUENCY_5"  # Never..Almost Always = 0..4 (wellbeing only)
    FREQUENCY_4 = "FREQUENCY_4"  # Not at all..Nearly every day = 0..3 (PHQ-8, GAD-7)
    YES_NO = "YES_NO"  # No=0, Yes=1 (PC-PTSD-5)
    YES_NO_DECLINE = "YES_NO_DECLINE"  # No=0, Yes=1, Prefer not to answer=2 (safety, D-40)


class InputMode(StrEnum):
    VOICE = "VOICE"
    TEXT = "TEXT"


class SessionStatus(StrEnum):
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class SessionErrorCode(StrEnum):
    MODEL_ERROR = "MODEL_ERROR"
    TIMEOUT = "TIMEOUT"
    STORAGE_ERROR = "STORAGE_ERROR"
    AUDIO_KEY_LOST = "AUDIO_KEY_LOST"  # RAM keystore lost on restart (D-45)
    QUEUE_UNAVAILABLE = "QUEUE_UNAVAILABLE"  # the job could not be enqueued (D-51)


class QuestionnaireStatus(StrEnum):
    SCORED = "SCORED"
    SKIPPED = "SKIPPED"
    INCOMPLETE = "INCOMPLETE"  # partly answered: never scored (D-38)


class Phq8Category(StrEnum):
    MINIMAL = "MINIMAL"
    MILD = "MILD"
    MODERATE = "MODERATE"
    MODERATELY_SEVERE = "MODERATELY_SEVERE"
    SEVERE = "SEVERE"


class Gad7Category(StrEnum):
    MINIMAL = "MINIMAL"
    MILD = "MILD"
    MODERATE = "MODERATE"
    SEVERE = "SEVERE"


class SafetyResponse(StrEnum):
    NO = "NO"
    YES = "YES"
    PREFER_NOT_TO_ANSWER = "PREFER_NOT_TO_ANSWER"
    UNANSWERED = "UNANSWERED"


class SafetyStatus(StrEnum):
    NO_REPORTED = "NO_REPORTED"  # never displayed as "safe" (D-40)
    YES_REPORTED = "YES_REPORTED"
    UNKNOWN = "UNKNOWN"  # unanswered or declined (D-38)


class MlLevel(StrEnum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    INCONCLUSIVE = "INCONCLUSIVE"  # never shown as Low (D-35)


class Confidence(StrEnum):
    HIGH = "HIGH"
    LOW = "LOW"


class InconclusiveReason(StrEnum):
    INSUFFICIENT_TEXT = "INSUFFICIENT_TEXT"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"  # no validated model deployed yet (Gate G1, D-51)


class TextSource(StrEnum):
    TYPED = "TYPED"
    TRANSCRIPT = "TRANSCRIPT"
    BOTH = "BOTH"
    NONE = "NONE"


class AlertStatus(StrEnum):
    NONE = "NONE"
    PENDING = "PENDING"
    REVIEWED = "REVIEWED"


class NotificationStatus(StrEnum):
    NOT_REQUIRED = "NOT_REQUIRED"
    NOT_SENT = "NOT_SENT"
    AWAITING_COUNSELOR = "AWAITING_COUNSELOR"
    SEEN = "SEEN"
    REVIEWED = "REVIEWED"
    WITHDRAWN = "WITHDRAWN"  # final; never resent (D-44)
    UNDELIVERABLE = "UNDELIVERABLE"


class NotificationReason(StrEnum):
    SHARING_OFF = "SHARING_OFF"
    NO_COUNSELOR_LINKED = "NO_COUNSELOR_LINKED"
    COUNSELOR_UNAVAILABLE = "COUNSELOR_UNAVAILABLE"


class Condition(StrEnum):
    DEPRESSION = "DEPRESSION"
    PTSD = "PTSD"


class Modality(StrEnum):
    TEXT = "TEXT"
    AUDIO = "AUDIO"


class AlertReason(StrEnum):
    SAFETY_QUESTION_YES = "SAFETY_QUESTION_YES"  # crisis
    CRISIS_LANGUAGE = "CRISIS_LANGUAGE"  # crisis
    PHQ8_POSITIVE = "PHQ8_POSITIVE"
    GAD7_POSITIVE = "GAD7_POSITIVE"
    PCPTSD5_POSITIVE = "PCPTSD5_POSITIVE"
    ML_HIGH_DEPRESSION = "ML_HIGH_DEPRESSION"
    ML_HIGH_PTSD = "ML_HIGH_PTSD"


def check_in(column: str, enum_cls: type[StrEnum], name: str, nullable: bool = False) -> CheckConstraint:
    """Build `CHECK (column IN (...))` from an enum, allowing NULL when the column is nullable."""
    values = ", ".join(f"'{m.value}'" for m in enum_cls)
    expr = f"{column} IN ({values})"
    if nullable:
        expr = f"{column} IS NULL OR {expr}"
    return CheckConstraint(expr, name=name)
