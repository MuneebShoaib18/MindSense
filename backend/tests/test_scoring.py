"""QuestionnaireScorer: every boundary value and completion state (03 §6, D-32, D-38 to D-41)."""

import pytest

from app.services import scoring as sc
from app.services.crisis import has_crisis_language


def phq(values):
    return {f"PHQ8_{i + 1}": v for i, v in enumerate(values)}


def gad(values):
    return {f"GAD7_{i + 1}": v for i, v in enumerate(values)}


@pytest.mark.parametrize(
    "total,category",
    [(0, "MINIMAL"), (4, "MINIMAL"), (5, "MILD"), (9, "MILD"), (10, "MODERATE"), (14, "MODERATE"),
     (15, "MODERATELY_SEVERE"), (19, "MODERATELY_SEVERE"), (20, "SEVERE"), (24, "SEVERE")],
)  # fmt: skip
def test_phq8_categories(total, category):
    values = [3] * (total // 3) + [total % 3] + [0] * 8
    s = sc.score_phq8(phq(values[:8]), skipped=False)
    assert (s.status, s.total, s.category) == ("SCORED", total, category)
    assert s.positive is (total >= 10)


@pytest.mark.parametrize(
    "total,category",
    [(4, "MINIMAL"), (5, "MILD"), (9, "MILD"), (10, "MODERATE"), (14, "MODERATE"), (15, "SEVERE"), (21, "SEVERE")],
)
def test_gad7_categories(total, category):
    values = ([3] * (total // 3) + [total % 3] + [0] * 7)[:7]
    s = sc.score_gad7(gad(values), skipped=False)
    assert (s.total, s.category, s.positive) == (total, category, total >= 10)


def test_partial_answers_are_never_scored():
    s = sc.score_phq8(phq([3] * 7), skipped=False)
    assert s == sc.Score("INCOMPLETE")


def test_skipped_or_untouched_is_skipped():
    assert sc.score_gad7({}, skipped=False).status == "SKIPPED"
    assert sc.score_gad7(gad([1] * 7), skipped=True).status == "SKIPPED"


def test_pcptsd5_exposure_no_scores_zero():
    s = sc.score_pcptsd5({"PCPTSD5_EXPOSURE": 0}, False, cutoff=4)
    assert (s.status, s.total, s.positive, s.trauma_exposure, s.cutoff_used) == ("SCORED", 0, False, False, 4)


@pytest.mark.parametrize("total,cutoff,positive", [(3, 4, False), (4, 4, True), (3, 3, True), (5, 4, True)])
def test_pcptsd5_configurable_cutoff(total, cutoff, positive):
    a = {"PCPTSD5_EXPOSURE": 1} | {f"PCPTSD5_{i}": int(i <= total) for i in range(1, 6)}
    s = sc.score_pcptsd5(a, False, cutoff)
    assert (s.status, s.total, s.positive, s.cutoff_used) == ("SCORED", total, positive, cutoff)


def test_pcptsd5_exposure_yes_without_all_items_is_incomplete():
    s = sc.score_pcptsd5({"PCPTSD5_EXPOSURE": 1, "PCPTSD5_1": 1}, False, 4)
    assert s.status == "INCOMPLETE" and s.total is None and s.positive is None


@pytest.mark.parametrize(
    "value,expected",
    [(0, ("NO", "NO_REPORTED")), (1, ("YES", "YES_REPORTED")), (2, ("PREFER_NOT_TO_ANSWER", "UNKNOWN")),
     (None, ("UNANSWERED", "UNKNOWN"))],
)  # fmt: skip
def test_safety_unanswered_or_declined_is_unknown(value, expected):
    answers = {} if value is None else {"SAFETY_1": value}
    assert sc.safety(answers) == expected


@pytest.mark.parametrize("text", ["I want to KILL MYSELF", "sometimes i feel suicidal", "I don’t want to live"])
def test_crisis_language_detected(text):
    assert has_crisis_language(text)


@pytest.mark.parametrize("text", ["", None, "I killed it at my exam", "this skill is hard", "I feel tired"])
def test_crisis_language_not_triggered_by_ordinary_text(text):
    assert not has_crisis_language(text)
