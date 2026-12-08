"""Mod-I before Gate G1: text cleaning, the sufficiency rule and speech to text (03 §7.1, §7.2; D-52)."""

import pytest
from sqlalchemy import text

from app.models.enums import TextSource
from app.services import stt
from app.services.stt import Segment, usable_transcript
from app.services.text_prep import check_sufficiency, clean, word_count
from tests.test_checkins import answer, audio_row, consented, start, submit_and_result, upload, wav, wellbeing

LONG = "I have not been sleeping well and I feel tired most days, and work has felt heavy for weeks now."


# ---- cleaning and counting ----


def test_clean_removes_tags_and_normalizes_spacing():
    assert clean("  [BLANK_AUDIO] I feel ok (music)  today ") == "I feel ok today"
    assert clean(None) == "" and clean("   ") == ""


def test_word_count_handles_contractions_and_punctuation():
    assert word_count("I don't know... maybe, it's fine!") == 6
    assert word_count("") == 0


@pytest.mark.parametrize(
    "typed,transcripts,source",
    [
        ([], [], TextSource.NONE),
        (["hello there"], [], TextSource.TYPED),
        ([], ["hello there"], TextSource.TRANSCRIPT),
        (["hello"], ["there"], TextSource.BOTH),
        (["  "], ["[BLANK_AUDIO]"], TextSource.NONE),  # empty after cleaning counts as no text
    ],
)
def test_text_source(typed, transcripts, source):
    assert check_sufficiency(typed, transcripts, 20).source == source


def test_sufficiency_boundary():
    words = " ".join(["word"] * 20)
    assert check_sufficiency([words], [], 20).sufficient
    assert not check_sufficiency([" ".join(["word"] * 19)], [], 20).sufficient
    # typed and transcript text are added together (03 §7.2)
    assert check_sufficiency([" ".join(["a"] * 10)], [" ".join(["b"] * 10)], 20).sufficient


# ---- transcript quality checks ----


def seg(t, lp=-0.3, ns=0.1, cr=1.5):
    return Segment(t, lp, ns, cr)


def test_only_good_segments_are_usable():
    segments = [
        seg(" I feel fine."),
        seg(" (silence)", ns=0.9),  # probably no speech
        seg(" mumble", lp=-1.5),  # low confidence
        seg(" thank you thank you thank you", cr=3.0),  # repetitive: likely hallucinated
        seg(" Mostly."),
    ]
    assert usable_transcript(segments) == "I feel fine. Mostly."


# ---- in the screening job ----


class FakeWhisper:
    def __init__(self, said):
        self.said, self.calls = said, []

    def segments(self, audio):
        self.calls.append(audio)
        return [seg(self.said)]


@pytest.fixture
def fake_stt():
    fakes = []

    def install(said):
        f = FakeWhisper(said)
        stt.set_transcriber(f)
        fakes.append(f)
        return f

    yield install
    stt.set_transcriber(None)


def voice_checkin(client, h):
    sid, _ = start(client, h, "VOICE")
    wellbeing(client, h, sid)
    data = wav(6)
    assert upload(client, h, sid, data).status_code == 201
    return sid, data


def transcript(engine, sid):
    with engine.connect() as c:
        return c.execute(
            text(
                "SELECT r.transcript_text, r.answer_text FROM responses r JOIN questions q ON q.id = r.question_id "
                "WHERE r.session_id = :s AND q.item_code = 'WB1'"
            ),
            {"s": sid},
        ).first()


def test_voice_answer_is_transcribed_from_memory_and_saved_separately(client, engine, fake_stt):
    f = fake_stt(LONG)
    h = consented(client)
    sid, data = voice_checkin(client, h)
    _, res = submit_and_result(client, h, sid)
    assert f.calls == [data]  # the decrypted recording was passed in memory
    t, typed = transcript(engine, sid)
    assert t == LONG and typed is None  # transcript kept apart from typed text (D-35)
    assert res["ml"]["textSource"] == "TRANSCRIPT"
    # Enough text, but no validated model yet: honest reason, never Low (D-51)
    assert res["ml"]["depression"]["level"] == "INCONCLUSIVE"
    assert res["ml"]["depression"]["reason"] == "MODEL_UNAVAILABLE"


def test_short_transcript_is_insufficient_text(client, fake_stt):
    fake_stt("Fine I guess.")
    h = consented(client)
    sid, _ = voice_checkin(client, h)
    _, res = submit_and_result(client, h, sid)
    assert res["ml"]["ptsd"]["level"] == "INCONCLUSIVE" and res["ml"]["ptsd"]["reason"] == "INSUFFICIENT_TEXT"


def test_typed_and_spoken_text_give_both(client, fake_stt):
    fake_stt(LONG)
    h = consented(client)
    sid, _ = voice_checkin(client, h)
    client.put(f"/api/v1/checkins/{sid}/texts/WB2", json={"text": "Also some worry."}, headers=h)
    _, res = submit_and_result(client, h, sid)
    assert res["ml"]["textSource"] == "BOTH"


def test_crisis_words_in_a_transcript_add_the_crisis_reason(client, fake_stt):
    fake_stt("Some nights I want to die and I do not know what to do anymore.")
    h = consented(client)
    sid, _ = voice_checkin(client, h)
    _, res = submit_and_result(client, h, sid)
    assert "CRISIS_LANGUAGE" in res["alertReasons"] and res["safety"]["crisis"] is True


def test_stt_unavailable_still_completes_with_scores(client, engine):
    # STT_ENABLED=false in tests: the model is "unavailable"
    h = consented(client)
    sid, _ = voice_checkin(client, h)
    answer(client, h, sid, **{f"PHQ8_{i}": 1 for i in range(1, 9)})
    _, res = submit_and_result(client, h, sid)
    assert res["questionnaires"]["phq8"]["total"] == 8
    assert res["ml"]["depression"]["reason"] == "INSUFFICIENT_TEXT"  # no text at all, never Low
    assert transcript(engine, sid)[0] is None


def test_retry_does_not_transcribe_again(client, engine, fake_stt):
    from app.core.db import SessionLocal
    from app.models import CheckInSession
    from app.worker.tasks import build_result

    f = fake_stt(LONG)
    h = consented(client)
    sid, _ = voice_checkin(client, h)
    submit_and_result(client, h, sid)
    with SessionLocal() as db:  # a second run of the pipeline on the same session
        build_result(db, db.get(CheckInSession, sid))
    assert len(f.calls) == 1


def test_no_audio_path_left_unencrypted(client, engine, fake_stt):
    fake_stt(LONG)
    h = consented(client)
    sid, data = voice_checkin(client, h)
    submit_and_result(client, h, sid)
    _, path, _ = audio_row(engine, sid)
    assert data[44:2000] not in open(path, "rb").read()
