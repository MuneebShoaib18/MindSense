"""Each test tries to store something an approved decision forbids, and expects PostgreSQL to refuse it.

These constraints are the last line of defence: even if a future bug in Python code tries to save a
partial score as a real score, or an unknown safety answer as "No", the database will not accept it.
"""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from tests.conftest import insert_result, make_session, make_user


def expect_refused(conn, fn):
    sp = conn.begin_nested()  # savepoint: lets the test continue after the expected error
    with pytest.raises(IntegrityError):
        fn()
    sp.rollback()


def test_valid_result_is_accepted(conn):
    s = make_session(conn, make_user(conn))
    assert insert_result(conn, s)


# --- Accounts and consent -------------------------------------------------------------------


def test_unknown_role_refused(conn):
    expect_refused(conn, lambda: make_user(conn, role="STUDENT"))


def test_one_consent_row_per_participant(conn):
    p = make_user(conn)
    sql = text("INSERT INTO consents (participant_id, policy_version) VALUES (:p, 'v1')")
    conn.execute(sql, {"p": p})
    expect_refused(conn, lambda: conn.execute(sql, {"p": p}))


def test_sharing_is_off_by_default(conn):
    p = make_user(conn)
    conn.execute(text("INSERT INTO consents (participant_id, policy_version) VALUES (:p, 'v1')"), {"p": p})
    granted, sharing = conn.execute(
        text("SELECT is_granted, sharing_enabled FROM consents WHERE participant_id = :p"), {"p": p}
    ).one()
    assert granted is False and sharing is False


def test_deleting_a_counselor_unlinks_but_keeps_participant_data(conn):
    p, c = make_user(conn), make_user(conn, role="COUNSELOR")
    conn.execute(
        text(
            "INSERT INTO consents (participant_id, counselor_id, policy_version, is_granted, "
            "sharing_enabled) VALUES (:p, :c, 'v1', true, true)"
        ),
        {"p": p, "c": c},
    )
    s = make_session(conn, p)
    insert_result(conn, s, notification_status="SEEN", notification_reason=None, notified_counselor_id=c)
    conn.execute(text("DELETE FROM users WHERE id = :c"), {"c": c})
    assert conn.execute(text("SELECT counselor_id FROM consents WHERE participant_id = :p"), {"p": p}).scalar() is None
    assert conn.execute(text("SELECT count(*) FROM screening_results WHERE session_id = :s"), {"s": s}).scalar() == 1


def test_deleting_a_participant_removes_all_their_data(conn):
    p = make_user(conn)
    s = make_session(conn, p)
    insert_result(conn, s)
    conn.execute(text("DELETE FROM users WHERE id = :p"), {"p": p})
    assert conn.execute(text("SELECT count(*) FROM checkin_sessions WHERE id = :s"), {"s": s}).scalar() == 0
    assert conn.execute(text("SELECT count(*) FROM screening_results WHERE session_id = :s"), {"s": s}).scalar() == 0


# --- Check-in sessions and responses ---------------------------------------------------------


def test_unknown_error_code_refused(conn):
    p = make_user(conn)
    expect_refused(
        conn,
        lambda: conn.execute(
            text(
                "INSERT INTO checkin_sessions (participant_id, input_mode, status, error_code) "
                "VALUES (:p, 'VOICE', 'FAILED', 'SOMETHING_ELSE')"
            ),
            {"p": p},
        ),
    )


def test_one_response_per_question_per_session(conn):
    s = make_session(conn, make_user(conn))
    q = conn.execute(text("SELECT id FROM questions WHERE item_code = 'WB1'")).scalar_one()
    sql = text("INSERT INTO responses (session_id, question_id, answer_value) VALUES (:s, :q, 2)")
    conn.execute(sql, {"s": s, "q": q})
    expect_refused(conn, lambda: conn.execute(sql, {"s": s, "q": q}))


# --- Questionnaires (D-38, D-39, D-41) -------------------------------------------------------


def test_incomplete_questionnaire_cannot_have_a_score(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(
        conn,
        lambda: insert_result(
            conn, s, gad7_status="INCOMPLETE", gad7_total=8, gad7_category="MILD", gad7_positive=False
        ),
    )


def test_scored_questionnaire_must_have_category_and_positive_flag(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(conn, lambda: insert_result(conn, s, phq8_positive=None))


def test_phq8_total_out_of_range_refused(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(conn, lambda: insert_result(conn, s, phq8_total=25))


def test_pcptsd5_no_exposure_must_score_zero(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(conn, lambda: insert_result(conn, s, pcptsd5_total=3))


def test_pcptsd5_scored_must_record_cutoff(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(conn, lambda: insert_result(conn, s, pcptsd5_cutoff_used=None))


# --- Safety (D-38, D-40) ---------------------------------------------------------------------


@pytest.mark.parametrize("response", ["UNANSWERED", "PREFER_NOT_TO_ANSWER"])
def test_unanswered_or_declined_safety_can_never_be_stored_as_no(conn, response):
    s = make_session(conn, make_user(conn))
    expect_refused(conn, lambda: insert_result(conn, s, safety_response=response, safety_status="NO_REPORTED"))


def test_yes_safety_must_be_yes_reported(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(conn, lambda: insert_result(conn, s, safety_response="YES", safety_status="UNKNOWN"))


# --- ML estimates (D-27, D-35) ---------------------------------------------------------------


def test_inconclusive_requires_a_reason(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(conn, lambda: insert_result(conn, s, ml_ptsd_reason=None))


def test_reason_only_allowed_when_inconclusive(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(
        conn,
        lambda: insert_result(
            conn,
            s,
            ml_depression_level="LOW",
            ml_depression_confidence="HIGH",
            ml_depression_reason="INSUFFICIENT_TEXT",
        ),
    )


def test_no_anxiety_ml_level_exists(conn):
    """D-27: no anxiety model in V1; anxiety comes only from GAD-7."""
    cols = [
        r[0]
        for r in conn.execute(
            text("SELECT column_name FROM information_schema.columns WHERE table_name = 'screening_results'")
        )
    ]
    assert not any(c.startswith("ml_anxiety") for c in cols)


# --- Idempotency (D-36) and notifications (D-43, D-44) ---------------------------------------


def test_second_result_for_same_session_refused(conn):
    """A retried job can never create a second result (and so never a second notification)."""
    s = make_session(conn, make_user(conn))
    insert_result(conn, s)
    expect_refused(conn, lambda: insert_result(conn, s))


def test_unknown_alert_reason_refused(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(conn, lambda: insert_result(conn, s, alert_reasons=["ML_HIGH_ANXIETY"]))


def test_not_sent_requires_reason(conn):
    s = make_session(conn, make_user(conn))
    expect_refused(conn, lambda: insert_result(conn, s, notification_reason=None))


def test_withdrawn_notification_is_storable(conn):
    """D-44: sharing off moves an unseen item to WITHDRAWN."""
    c = make_user(conn, role="COUNSELOR")
    s = make_session(conn, make_user(conn))
    assert insert_result(conn, s, notification_status="WITHDRAWN", notification_reason=None, notified_counselor_id=c)
