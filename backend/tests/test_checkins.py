"""UC-04, UC-05, UC-11: check-in capture, submit, screening job, results and audio erasure."""

import io
import os
import uuid
import wave
from datetime import UTC, datetime, timedelta

import pytest
from cryptography.exceptions import InvalidTag
from sqlalchemy import text

from app.services import audio_crypto
from app.worker.tasks import delete_expired_audio
from tests.api_helpers import admin, approved_counselor, participant

WB = [f"WB{i}" for i in range(1, 8)]


def consented(client):
    h = participant(client)
    client.put("/api/v1/privacy/consent", json={"isGranted": True, "policyVersion": "1.0"}, headers=h)
    return h


def start(client, h, mode="TEXT"):
    r = client.post("/api/v1/checkins", json={"inputMode": mode}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["sessionId"], r.json()


def answer(client, h, sid, **values):
    return client.put(
        f"/api/v1/checkins/{sid}/answers",
        json={"answers": [{"itemCode": k, "value": v} for k, v in values.items()]},
        headers=h,
    )


def wellbeing(client, h, sid, v=2):
    assert answer(client, h, sid, **{c: v for c in WB}).status_code == 200


def submit_and_result(client, h, sid):
    r = client.patch(f"/api/v1/checkins/{sid}/submit", headers=h)
    assert r.status_code == 202, r.text
    st = client.get(f"/api/v1/checkins/{sid}/status", headers=h).json()
    assert st["status"] == "COMPLETED", st
    return r.json(), client.get(f"/api/v1/results/{st['resultId']}", headers=h).json()


def wav(seconds: float) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * int(8000 * seconds))
    return buf.getvalue()


def upload(client, h, sid, data, ctype="audio/wav", code="WB1", duration=None):
    form = {"durationS": str(duration)} if duration is not None else {}
    return client.post(f"/api/v1/checkins/{sid}/audio/{code}", files={"file": ("a", data, ctype)}, data=form, headers=h)


# ---- starting and answering ----


def test_checkin_needs_consent(client):
    r = client.post("/api/v1/checkins", json={"inputMode": "TEXT"}, headers=participant(client))
    assert r.status_code == 403 and r.json()["error"]["code"] == "CONSENT_REQUIRED"


def test_start_returns_all_sections_with_published_options(client):
    _, body = start(client, consented(client))
    sections = {s["instrument"]: s for s in body["sections"]}
    assert list(sections) == ["WELLBEING", "PHQ8", "GAD7", "PCPTSD5", "SAFETY"]
    assert len(sections["WELLBEING"]["items"]) == 7 and not sections["WELLBEING"]["skippable"]
    assert [o["label"] for o in sections["SAFETY"]["options"]] == ["No", "Yes", "Prefer not to answer"]
    assert sections["PHQ8"]["options"][3]["label"] == "Nearly every day"


def test_values_are_range_checked(client):
    h = consented(client)
    sid, _ = start(client, h)
    assert answer(client, h, sid, PHQ8_1=4).json()["error"]["code"] == "INVALID_VALUE"
    assert answer(client, h, sid, NOPE=1).status_code == 422


def test_safety_yes_returns_crisis_immediately(client):
    h = consented(client)
    sid, _ = start(client, h)
    assert answer(client, h, sid, SAFETY_1=1).json()["crisis"] is True
    assert answer(client, h, sid, SAFETY_1=2).json()["crisis"] is False


def test_crisis_words_in_text_return_crisis(client):
    h = consented(client)
    sid, _ = start(client, h)
    r = client.put(f"/api/v1/checkins/{sid}/texts/WB1", json={"text": "Some days I want to die"}, headers=h)
    assert r.json() == {"saved": True, "crisis": True}


def test_text_limit_and_only_on_wellbeing(client):
    h = consented(client)
    sid, _ = start(client, h)
    r = client.put(f"/api/v1/checkins/{sid}/texts/WB1", json={"text": "word " * 401}, headers=h)
    assert r.json()["error"]["code"] == "TEXT_TOO_LONG"
    assert client.put(f"/api/v1/checkins/{sid}/texts/PHQ8_1", json={"text": "x"}, headers=h).status_code == 422


def test_pcptsd5_items_rejected_after_exposure_no(client):
    h = consented(client)
    sid, _ = start(client, h)
    answer(client, h, sid, PCPTSD5_EXPOSURE=1, PCPTSD5_1=1)
    answer(client, h, sid, PCPTSD5_EXPOSURE=0)  # changing to No removes the symptom answers
    assert answer(client, h, sid, PCPTSD5_2=1).status_code == 422
    state = client.get(f"/api/v1/checkins/{sid}", headers=h).json()
    assert "PCPTSD5_1" not in state["answers"]


def test_wellbeing_cannot_be_skipped_and_skip_clears_answers(client):
    h = consented(client)
    sid, _ = start(client, h)
    r = client.put(f"/api/v1/checkins/{sid}/sections/WELLBEING/skip", json={"skipped": True}, headers=h)
    assert r.json()["error"]["code"] == "NOT_SKIPPABLE"
    answer(client, h, sid, GAD7_1=2)
    client.put(f"/api/v1/checkins/{sid}/sections/GAD7/skip", json={"skipped": True}, headers=h)
    state = client.get(f"/api/v1/checkins/{sid}", headers=h).json()
    assert state["skipped"] == ["GAD7"] and "GAD7_1" not in state["answers"]


def test_other_participants_cannot_see_a_session(client):
    h = consented(client)
    sid, _ = start(client, h)
    other = consented(client)
    assert client.get(f"/api/v1/checkins/{sid}", headers=other).status_code == 404
    assert answer(client, other, sid, WB1=1).status_code == 404


# ---- submit and the screening job ----


def test_submit_requires_all_wellbeing_answers(client):
    h = consented(client)
    sid, _ = start(client, h)
    answer(client, h, sid, WB1=1)
    r = client.patch(f"/api/v1/checkins/{sid}/submit", headers=h)
    assert r.status_code == 422 and r.json()["error"]["missing"] == WB[1:]


def test_minimal_submit_gives_skipped_unknown_and_inconclusive(client):
    h = consented(client)
    sid, _ = start(client, h)
    wellbeing(client, h, sid)
    sub, res = submit_and_result(client, h, sid)
    assert set(sub["warnings"]) == {"PHQ8_NOT_STARTED", "GAD7_NOT_STARTED", "PCPTSD5_NOT_STARTED", "SAFETY_UNANSWERED"}
    q = res["questionnaires"]
    assert q["phq8"] == {"status": "SKIPPED", "total": None, "max": 24, "category": None, "positiveScreen": None}
    assert res["safety"]["status"] == "UNKNOWN" and res["safety"]["crisis"] is False
    # No text: INCONCLUSIVE because of insufficient text, never Low (D-35)
    assert res["ml"]["depression"]["level"] == "INCONCLUSIVE"
    assert res["ml"]["depression"]["reason"] == "INSUFFICIENT_TEXT"
    assert res["counselorNotification"]["status"] == "NOT_REQUIRED"
    assert "not a medical diagnosis" in res["disclaimer"]


def test_full_checkin_scores_independently(client):
    h = consented(client)
    sid, _ = start(client, h)
    wellbeing(client, h, sid)
    client.put(f"/api/v1/checkins/{sid}/texts/WB2", json={"text": "I have been tired lately."}, headers=h)
    answer(client, h, sid, **{f"PHQ8_{i}": 2 for i in range(1, 9)})  # 16: moderately severe, positive
    answer(client, h, sid, GAD7_1=1, GAD7_2=1)  # incomplete: never scored
    answer(client, h, sid, PCPTSD5_EXPOSURE=0, SAFETY_1=0)
    sub, res = submit_and_result(client, h, sid)
    assert sub["warnings"] == ["GAD7_INCOMPLETE"]
    q = res["questionnaires"]
    assert (q["phq8"]["total"], q["phq8"]["category"], q["phq8"]["positiveScreen"]) == (16, "MODERATELY_SEVERE", True)
    assert q["gad7"]["status"] == "INCOMPLETE" and q["gad7"]["total"] is None
    assert (q["pcptsd5"]["status"], q["pcptsd5"]["total"], q["pcptsd5"]["cutoffUsed"]) == ("SCORED", 0, 4)
    assert res["safety"]["status"] == "NO_REPORTED"
    assert res["alertReasons"] == ["PHQ8_POSITIVE"]
    # 5 words is below NLP_MIN_WORDS: insufficient text, never Low (D-35, D-52)
    assert res["ml"]["ptsd"]["reason"] == "INSUFFICIENT_TEXT" and res["ml"]["textSource"] == "TYPED"
    assert "phq8Total" not in str(res["ml"])  # sections are never combined (D-34)


def test_double_submit_and_locked_after_submit(client):
    h = consented(client)
    sid, _ = start(client, h)
    wellbeing(client, h, sid)
    submit_and_result(client, h, sid)
    assert client.patch(f"/api/v1/checkins/{sid}/submit", headers=h).json()["error"]["code"] == "ALREADY_SUBMITTED"
    assert answer(client, h, sid, WB1=0).json()["error"]["code"] == "SESSION_LOCKED"


def test_job_is_idempotent(client, engine):
    from app.worker.tasks import screen_session

    h = consented(client)
    sid, _ = start(client, h)
    wellbeing(client, h, sid)
    submit_and_result(client, h, sid)
    assert screen_session.apply(args=[sid]).get() == "skipped"
    with engine.connect() as c:
        n = c.execute(text("SELECT count(*) FROM screening_results WHERE session_id = :s"), {"s": sid}).scalar()
    assert n == 1


def test_queue_down_marks_failed_then_retry_works(client, monkeypatch):
    from app.worker import tasks

    h = consented(client)
    sid, _ = start(client, h)
    wellbeing(client, h, sid)

    def broken(*a, **k):
        raise ConnectionError("redis down")

    monkeypatch.setattr(tasks.screen_session, "delay", broken)
    client.patch(f"/api/v1/checkins/{sid}/submit", headers=h)
    st = client.get(f"/api/v1/checkins/{sid}/status", headers=h).json()
    assert (st["status"], st["errorCode"]) == ("FAILED", "QUEUE_UNAVAILABLE")
    monkeypatch.undo()
    assert client.post(f"/api/v1/checkins/{sid}/retry", headers=h).status_code == 202
    assert client.get(f"/api/v1/checkins/{sid}/status", headers=h).json()["status"] == "COMPLETED"


def test_results_are_private(client):
    h = consented(client)
    sid, _ = start(client, h)
    wellbeing(client, h, sid)
    _, res = submit_and_result(client, h, sid)
    assert client.get(f"/api/v1/results/{res['resultId']}", headers=consented(client)).status_code == 404
    assert client.get(f"/api/v1/results/{res['resultId']}", headers=admin(client)).status_code == 403


# ---- consent-gated notifications (D-43) ----


def crisis_checkin(client, h):
    sid, _ = start(client, h)
    wellbeing(client, h, sid)
    answer(client, h, sid, SAFETY_1=1)
    return submit_and_result(client, h, sid)[1]


def test_crisis_with_sharing_off_is_not_sent_but_still_crisis(client):
    res = crisis_checkin(client, consented(client))
    assert res["safety"]["crisis"] is True and res["safety"]["crisisReasons"] == ["SAFETY_QUESTION_YES"]
    n = res["counselorNotification"]
    assert (n["status"], n["reason"]) == ("NOT_SENT", "SHARING_OFF")


def test_crisis_with_sharing_on_notifies_linked_counselor(client):
    a = admin(client)
    _, cid, code = approved_counselor(client, a)
    h = consented(client)
    client.post("/api/v1/privacy/link", json={"inviteCode": code, "sharingEnabled": True}, headers=h)
    n = crisis_checkin(client, h)["counselorNotification"]
    assert n["status"] == "AWAITING_COUNSELOR" and n["counselorName"] == "Test Person" and n["createdAt"]


def test_linked_but_sharing_off_is_not_sent(client):
    a = admin(client)
    _, _, code = approved_counselor(client, a)
    h = consented(client)
    client.post("/api/v1/privacy/link", json={"inviteCode": code, "sharingEnabled": False}, headers=h)
    assert crisis_checkin(client, h)["counselorNotification"]["reason"] == "SHARING_OFF"


def test_deactivated_counselor_is_unavailable(client):
    a = admin(client)
    _, cid, code = approved_counselor(client, a)
    h = consented(client)
    client.post("/api/v1/privacy/link", json={"inviteCode": code, "sharingEnabled": True}, headers=h)
    client.patch(f"/api/v1/admin/users/{cid}", json={"action": "DEACTIVATE"}, headers=a)
    assert crisis_checkin(client, h)["counselorNotification"]["reason"] == "COUNSELOR_UNAVAILABLE"


# ---- audio: validation, encryption and cryptographic erasure (03 §8.3) ----


def audio_row(engine, sid):
    with engine.connect() as c:
        return c.execute(
            text(
                "SELECT r.id, r.audio_path, r.audio_deleted_at FROM responses r "
                "JOIN questions q ON q.id = r.question_id WHERE r.session_id = :s AND q.item_code = 'WB1'"
            ),
            {"s": sid},
        ).first()


def test_audio_only_in_voice_mode_and_validated(client):
    h = consented(client)
    sid, _ = start(client, h, "TEXT")
    assert upload(client, h, sid, wav(6)).json()["error"]["code"] == "NOT_VOICE_MODE"
    sid, _ = start(client, h, "VOICE")
    assert upload(client, h, sid, wav(3)).json()["error"]["code"] == "AUDIO_TOO_SHORT"
    assert upload(client, h, sid, wav(121)).json()["error"]["code"] == "AUDIO_TOO_LONG"
    assert upload(client, h, sid, b"x", ctype="video/mp4").json()["error"]["code"] == "AUDIO_BAD_TYPE"
    big = os.urandom(11 * 1024 * 1024)
    assert upload(client, h, sid, big, "audio/webm", duration=60).json()["error"]["code"] == "AUDIO_TOO_LARGE"


def test_audio_is_encrypted_at_rest_and_decryptable_until_erased(client, engine):
    h = consented(client)
    sid, _ = start(client, h, "VOICE")
    data = wav(6)
    r = upload(client, h, sid, data)
    assert r.status_code == 201 and r.json()["durationS"] == 6.0
    rid, path, _ = audio_row(engine, sid)
    raw = open(path, "rb").read()
    assert data[44:2000] not in raw  # no plaintext on disk
    assert audio_crypto.decrypt(rid, path) == data
    # Re-recording destroys the old key: even a saved copy of the old file can never be read again
    copy = path + ".leftover"
    open(copy, "wb").write(raw)
    upload(client, h, sid, wav(7))
    assert not os.path.exists(path)
    with pytest.raises(InvalidTag):  # the only key left is the new recording's key
        audio_crypto.decrypt(rid, copy)
    os.unlink(copy)


def test_webm_uses_reported_duration(client):
    h = consented(client)
    sid, _ = start(client, h, "VOICE")
    assert upload(client, h, sid, b"\x1a\x45\xdf\xa3" + os.urandom(500), "audio/webm", duration=8).status_code == 201
    assert upload(client, h, sid, b"\x1a\x45\xdf\xa3", "audio/webm").json()["error"]["code"] == "AUDIO_BAD_TYPE"


def test_cancel_erases_audio_at_once(client, engine):
    h = consented(client)
    sid, _ = start(client, h, "VOICE")
    upload(client, h, sid, wav(6))
    rid, path, _ = audio_row(engine, sid)
    assert client.post(f"/api/v1/checkins/{sid}/cancel", headers=h).status_code == 204
    _, new_path, deleted_at = audio_row(engine, sid)
    assert new_path is None and deleted_at and not audio_crypto.has_key(rid) and not os.path.exists(path)


def test_hourly_cleanup_erases_after_24h(client, engine):
    h = consented(client)
    sid, _ = start(client, h, "VOICE")
    wellbeing(client, h, sid)
    upload(client, h, sid, wav(6))
    submit_and_result(client, h, sid)
    rid, path, _ = audio_row(engine, sid)
    assert delete_expired_audio() == 0  # not yet 24 h
    with engine.begin() as c:
        c.execute(
            text("UPDATE checkin_sessions SET finished_at = :t WHERE id = :s"),
            {"t": datetime.now(UTC) - timedelta(hours=25), "s": sid},
        )
    assert delete_expired_audio() == 1
    assert not audio_crypto.has_key(rid) and not os.path.exists(path)
    assert delete_expired_audio() == 0  # idempotent


def test_lost_key_fails_with_audio_key_lost(client, engine):
    h = consented(client)
    sid, _ = start(client, h, "VOICE")
    wellbeing(client, h, sid)
    upload(client, h, sid, wav(6))
    rid, _, _ = audio_row(engine, sid)
    audio_crypto._key_path(rid).unlink()  # simulates a server restart wiping the RAM keystore
    client.patch(f"/api/v1/checkins/{sid}/submit", headers=h)
    st = client.get(f"/api/v1/checkins/{sid}/status", headers=h).json()
    assert (st["status"], st["errorCode"], st["resultId"]) == ("FAILED", "AUDIO_KEY_LOST", None)
    assert client.post(f"/api/v1/checkins/{sid}/retry", headers=h).json()["error"]["code"] == "AUDIO_KEY_LOST"


def test_account_deletion_erases_audio(client, engine):
    h = consented(client)
    sid, _ = start(client, h, "VOICE")
    upload(client, h, sid, wav(6))
    rid, path, _ = audio_row(engine, sid)
    client.request("DELETE", "/api/v1/account", json={"confirm": True}, headers=h)
    assert not audio_crypto.has_key(rid) and not os.path.exists(path)


def test_no_key_material_in_database(client, engine):
    h = consented(client)
    sid, _ = start(client, h, "VOICE")
    upload(client, h, sid, wav(6))
    rid, _, _ = audio_row(engine, sid)
    key_blob = audio_crypto._key_path(rid).read_bytes()
    with engine.connect() as c:
        dump = str(c.execute(text("SELECT row_to_json(r) FROM responses r")).all())
    assert key_blob.hex() not in dump and str(uuid.UUID(str(rid))) in dump
