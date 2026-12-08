"""Mod-II before Gate G1: speech detection, quality score Q, features and pipeline storage (03 §7.1, D-54)."""

import numpy as np
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.services import audio_intel as A
from tests.audio_synth import SR, to_wav, voice_like
from tests.test_checkins import consented, start, submit_and_result, upload, wellbeing

Q_MIN, MIN_SPEECH = 0.45, 5.0


def run(x):
    return A.analyze_signal(x, Q_MIN, MIN_SPEECH)


# ---- speech detection ----


def test_silence_is_never_speech():
    a = run(np.zeros(SR * 8, np.float32))
    assert a.speech_s == 0 and a.quality == 0 and not a.valid and a.features == {}


def test_voice_like_signal_is_detected_and_pauses_are_excluded():
    a = run(voice_like(seconds=8, pause_every=2, pause_s=0.6))
    # 8 s with 4 pauses of 0.6 s: about 5.6 s of speech (VAD frames are 30 ms)
    assert 5.0 <= a.speech_s <= 6.6
    assert a.features["pause_count"] == 3  # pauses inside speech only, not the trailing one


# ---- quality score Q and the rejection rules (03 §7.1) ----


def test_clean_recording_passes():
    a = run(voice_like())
    assert a.valid and a.quality >= 0.8


def test_heavy_noise_is_rejected():
    a = run(voice_like(noise=0.2))
    assert not a.valid and a.quality < Q_MIN


def test_heavy_clipping_is_rejected():
    a = run(np.clip(voice_like(gain=3), -1, 1))
    assert a.quality_parts["clipped_ratio"] > 0.02 and not a.valid


def test_too_little_speech_is_rejected_even_with_good_quality():
    a = run(voice_like(seconds=3))
    assert a.quality >= Q_MIN and a.speech_s < MIN_SPEECH and not a.valid
    assert a.features == {}  # no features from a rejected recording


def test_quality_is_always_between_0_and_1():
    rng = np.random.default_rng(1)
    for x in (voice_like(), rng.standard_normal(SR * 6).astype(np.float32), np.ones(SR * 6, np.float32)):
        assert 0.0 <= run(np.clip(x, -1, 1)).quality <= 1.0


# ---- features ----


def test_features_cover_egemaps_spectral_and_pauses_and_are_finite():
    f = run(voice_like()).features
    assert sum(k.startswith("egemaps_") for k in f) == 88  # full eGeMAPS v02 functionals
    assert "mfcc1_mean" in f and "spectral_centroid_mean" in f and "pauses_per_min" in f
    assert all(np.isfinite(v) for v in f.values())


def test_pitch_feature_tracks_the_voice():
    f = run(voice_like()).features
    # 125 Hz is about 26 semitones above 27.5 Hz
    assert 24 < f["egemaps_F0semitoneFrom27.5Hz_sma3nz_amean"] < 28


def test_decodes_wav_bytes_at_another_sample_rate():
    import librosa

    x8k = librosa.resample(voice_like(), orig_sr=SR, target_sr=8000)
    a = A.analyze(to_wav(x8k, sr=8000), Q_MIN, MIN_SPEECH)
    assert a.valid and 7.5 < a.duration_s < 8.5


def test_undecodable_bytes_raise_audio_unavailable():
    with pytest.raises(A.AudioUnavailable):
        A.analyze(b"not audio at all", Q_MIN, MIN_SPEECH)


# ---- pipeline: stored per recording, numbers only, AI still Inconclusive ----


def audio_cols(engine, sid):
    with engine.connect() as c:
        return c.execute(
            text(
                "SELECT r.audio_quality, r.audio_speech_s, r.audio_valid, r.audio_features FROM responses r "
                "JOIN questions q ON q.id = r.question_id WHERE r.session_id = :s AND q.item_code = 'WB1'"
            ),
            {"s": sid},
        ).first()


def voice_session(client, h, signal):
    sid, _ = start(client, h, "VOICE")
    wellbeing(client, h, sid)
    assert upload(client, h, sid, to_wav(signal), duration=len(signal) / SR).status_code == 201
    return sid


def test_pipeline_stores_quality_and_features_for_a_good_recording(client, engine):
    h = consented(client)
    sid = voice_session(client, h, voice_like())
    _, res = submit_and_result(client, h, sid)
    q, speech, valid, feats = audio_cols(engine, sid)
    assert valid is True and q >= 0.8 and speech >= 5
    assert len(feats) > 100 and "egemaps_loudness_sma3_amean" in feats
    # No audio model yet (Gate G1): features change no result (D-35, D-54)
    assert res["ml"]["depression"]["level"] == "INCONCLUSIVE"


def test_pipeline_rejects_a_silent_recording_without_features(client, engine):
    h = consented(client)
    sid = voice_session(client, h, np.zeros(SR * 6, np.float32))
    submit_and_result(client, h, sid)
    q, speech, valid, feats = audio_cols(engine, sid)
    assert q == 0 and speech == 0 and valid is False and feats is None


def test_pipeline_completes_when_audio_analysis_is_off(client, engine, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "audio_analysis_enabled", False)
    h = consented(client)
    sid = voice_session(client, h, voice_like())
    submit_and_result(client, h, sid)
    assert audio_cols(engine, sid) == (None, None, None, None)


def test_database_refuses_features_on_an_invalid_recording(client, engine):
    h = consented(client)
    sid = voice_session(client, h, np.zeros(SR * 6, np.float32))
    submit_and_result(client, h, sid)
    with pytest.raises(IntegrityError), engine.begin() as c:
        c.execute(
            text("UPDATE responses SET audio_features = '{\"x\": 1}' WHERE session_id = :s AND audio_valid IS FALSE"),
            {"s": sid},
        )
    with pytest.raises(IntegrityError), engine.begin() as c:
        c.execute(text("UPDATE responses SET audio_quality = 1.5 WHERE session_id = :s"), {"s": sid})
