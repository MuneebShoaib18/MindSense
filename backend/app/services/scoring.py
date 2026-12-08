"""QuestionnaireScorer: deterministic scoring of PHQ-8, GAD-7 and PC-PTSD-5, and the safety status.

Rules (03 §6, D-32, D-34, D-38 to D-41):
- each questionnaire is processed independently;
- SCORED only when every required item is answered; partly answered is INCOMPLETE and is never scored;
- SKIPPED when the participant skipped it, or answered nothing;
- the category and the positive-screen flag are separate results;
- PC-PTSD-5: exposure No scores 0; the cut-off is configurable and is stored with the result.
No ML is ever used here.
"""

from dataclasses import dataclass

from app.models.enums import Gad7Category, Phq8Category, QuestionnaireStatus, SafetyResponse, SafetyStatus

PHQ8_CODES = [f"PHQ8_{i}" for i in range(1, 9)]
GAD7_CODES = [f"GAD7_{i}" for i in range(1, 8)]
PCPTSD5_EXPOSURE = "PCPTSD5_EXPOSURE"
PCPTSD5_CODES = [f"PCPTSD5_{i}" for i in range(1, 6)]
SAFETY_CODE = "SAFETY_1"


@dataclass(frozen=True)
class Score:
    status: str
    total: int | None = None
    category: str | None = None
    positive: bool | None = None


@dataclass(frozen=True)
class PtsdScore:
    status: str
    trauma_exposure: bool | None = None
    total: int | None = None
    positive: bool | None = None
    cutoff_used: int | None = None


def _status(answers: dict[str, int], codes: list[str], skipped: bool) -> str:
    given = [c for c in codes if c in answers]
    if skipped or not given:
        return QuestionnaireStatus.SKIPPED
    return QuestionnaireStatus.SCORED if len(given) == len(codes) else QuestionnaireStatus.INCOMPLETE


def phq8_category(total: int) -> Phq8Category:
    if total <= 4:
        return Phq8Category.MINIMAL
    if total <= 9:
        return Phq8Category.MILD
    if total <= 14:
        return Phq8Category.MODERATE
    if total <= 19:
        return Phq8Category.MODERATELY_SEVERE
    return Phq8Category.SEVERE


def gad7_category(total: int) -> Gad7Category:
    if total <= 4:
        return Gad7Category.MINIMAL
    if total <= 9:
        return Gad7Category.MILD
    if total <= 14:
        return Gad7Category.MODERATE
    return Gad7Category.SEVERE


def score_phq8(answers: dict[str, int], skipped: bool, cutoff: int = 10) -> Score:
    status = _status(answers, PHQ8_CODES, skipped)
    if status != QuestionnaireStatus.SCORED:
        return Score(status)
    total = sum(answers[c] for c in PHQ8_CODES)
    return Score(status, total, phq8_category(total), total >= cutoff)


def score_gad7(answers: dict[str, int], skipped: bool, cutoff: int = 10) -> Score:
    status = _status(answers, GAD7_CODES, skipped)
    if status != QuestionnaireStatus.SCORED:
        return Score(status)
    total = sum(answers[c] for c in GAD7_CODES)
    return Score(status, total, gad7_category(total), total >= cutoff)


def score_pcptsd5(answers: dict[str, int], skipped: bool, cutoff: int) -> PtsdScore:
    exposure = answers.get(PCPTSD5_EXPOSURE)
    symptoms = [c for c in PCPTSD5_CODES if c in answers]
    if skipped or (exposure is None and not symptoms):
        return PtsdScore(QuestionnaireStatus.SKIPPED)
    if exposure is None:
        return PtsdScore(QuestionnaireStatus.INCOMPLETE)
    if exposure == 0:  # no exposure: the screen is complete with a total of 0 (D-41)
        return PtsdScore(QuestionnaireStatus.SCORED, False, 0, False, cutoff)
    if len(symptoms) < len(PCPTSD5_CODES):
        return PtsdScore(QuestionnaireStatus.INCOMPLETE, True)
    total = sum(answers[c] for c in PCPTSD5_CODES)
    return PtsdScore(QuestionnaireStatus.SCORED, True, total, total >= cutoff, cutoff)


def safety(answers: dict[str, int]) -> tuple[SafetyResponse, SafetyStatus]:
    """Unanswered or "Prefer not to answer" is UNKNOWN, never NO (D-38, D-40)."""
    value = answers.get(SAFETY_CODE)
    if value == 1:
        return SafetyResponse.YES, SafetyStatus.YES_REPORTED
    if value == 0:
        return SafetyResponse.NO, SafetyStatus.NO_REPORTED
    if value == 2:
        return SafetyResponse.PREFER_NOT_TO_ANSWER, SafetyStatus.UNKNOWN
    return SafetyResponse.UNANSWERED, SafetyStatus.UNKNOWN
