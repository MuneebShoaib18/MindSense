"""Audio Intelligence before Gate G1 (Mod-II; 03 §7.1, D-54): preprocessing, speech detection,
the quality score Q and acoustic features for one recording.

Privacy (D-42, D-45): everything runs in memory on the project server. Audio is never written to
disk here, never logged, and never sent anywhere. Only numbers (quality, speech seconds, features)
are returned and stored. There is still no audio model: these features feed the Depression and
PTSD audio models after Gate G1 (Phase 5 training) and fusion (Phase 6).

Placeholders: the Q weights and sub-score ranges below are first estimates and must be re-checked
during validation (03 §7.3). The 0.45 and 5 s rejection rules come from 03 §7.1.
"""

from __future__ import annotations

import io
import math
from dataclasses import dataclass, field

import numpy as np

SR = 16_000  # 03 §7.1: 16 kHz mono
FRAME_MS = 30  # webrtcvad accepts 10, 20 or 30 ms frames
VAD_MODE = 2  # 0 (least) to 3 (most aggressive) at rejecting non-speech
MIN_PAUSE_S = 0.25  # a gap between speech runs shorter than this is not counted as a pause

# Quality score Q (D-54): weighted geometric mean of three parts, each 0 to 1.
# PLACEHOLDER weights and ranges, re-checked during validation.
Q_WEIGHTS = {"snr": 0.5, "speech_ratio": 0.25, "clipping": 0.25}
SNR_DB_RANGE = (5.0, 25.0)  # SNR at or below 5 dB scores 0, at or above 25 dB scores 1
SPEECH_RATIO_FULL = 0.5  # half the clip being speech or more scores 1
CLIP_LEVEL = 0.99  # |sample| at or above this counts as clipped
CLIP_RATIO_ZERO = 0.02  # 2% clipped samples or more scores 0


class AudioUnavailable(Exception):
    """An audio library is missing or the recording could not be decoded."""


@dataclass
class AudioAnalysis:
    duration_s: float
    speech_s: float
    quality: float  # Q in [0, 1]
    valid: bool  # Q >= q_min and speech_s >= min_speech_s
    quality_parts: dict[str, float] = field(default_factory=dict)
    features: dict[str, float] = field(default_factory=dict)


# ---- preprocessing ----


def decode(audio: bytes) -> np.ndarray:
    """Any browser format (webm/opus, wav, ...) to float32 mono 16 kHz, in memory (PyAV/FFmpeg)."""
    try:
        from faster_whisper import decode_audio
    except ImportError as exc:  # pragma: no cover
        raise AudioUnavailable("PyAV decoder is not installed") from exc
    try:
        return decode_audio(io.BytesIO(audio), sampling_rate=SR).astype(np.float32)
    except Exception as exc:
        raise AudioUnavailable("recording could not be decoded") from exc


def preprocess(x: np.ndarray) -> np.ndarray:
    """Remove DC offset. Loudness is not normalised here so clipping and SNR stay measurable."""
    x = np.asarray(x, dtype=np.float32)
    return x - x.mean() if x.size else x


# ---- speech detection ----


def speech_mask(x: np.ndarray) -> np.ndarray:
    """One bool per 30 ms frame: True where webrtcvad hears speech. Silence never counts as speech."""
    try:
        import webrtcvad
    except ImportError as exc:
        raise AudioUnavailable("webrtcvad is not installed") from exc
    n = SR * FRAME_MS // 1000
    frames = len(x) // n
    if frames == 0:
        return np.zeros(0, dtype=bool)
    pcm = (np.clip(x[: frames * n], -1, 1) * 32767).astype("<i2")
    vad = webrtcvad.Vad(VAD_MODE)
    rms = np.sqrt(np.mean(pcm.reshape(frames, n).astype(np.float64) ** 2, axis=1))
    mask = np.array([vad.is_speech(pcm[i * n : (i + 1) * n].tobytes(), SR) for i in range(frames)], dtype=bool)
    return mask & (rms > 30)  # near-digital silence (about -60 dBFS) is never speech


def runs(mask: np.ndarray, value: bool) -> list[int]:
    """Lengths (in frames) of consecutive runs equal to value."""
    out, count = [], 0
    for m in mask:
        if m == value:
            count += 1
        elif count:
            out.append(count)
            count = 0
    if count:
        out.append(count)
    return out


# ---- quality score Q ----


def _scale(v: float, lo: float, hi: float) -> float:
    return float(min(1.0, max(0.0, (v - lo) / (hi - lo))))


def quality(x: np.ndarray, mask: np.ndarray) -> tuple[float, dict[str, float]]:
    n = SR * FRAME_MS // 1000
    frames = len(mask)
    if frames == 0:
        return 0.0, {"snr_db": 0.0, "speech_ratio": 0.0, "clipped_ratio": 0.0}
    energy = np.mean(x[: frames * n].reshape(frames, n).astype(np.float64) ** 2, axis=1) + 1e-12
    speech_e = energy[mask]
    noise_e = energy[~mask]
    if speech_e.size == 0:
        snr_db = 0.0
    else:
        noise = np.median(noise_e) if noise_e.size else np.percentile(energy, 10)
        snr_db = 10 * math.log10(float(np.mean(speech_e)) / float(noise))
    speech_ratio = float(mask.mean())
    clipped = float(np.mean(np.abs(x) >= CLIP_LEVEL)) if x.size else 0.0
    parts = {
        "snr": _scale(snr_db, *SNR_DB_RANGE),
        "speech_ratio": _scale(speech_ratio, 0.0, SPEECH_RATIO_FULL),
        "clipping": 1.0 - _scale(clipped, 0.0, CLIP_RATIO_ZERO),
    }
    # Weighted geometric mean: one very bad part (no speech, heavy noise or clipping) pulls Q to 0,
    # which a weighted average would hide.
    q = math.prod(parts[k] ** w for k, w in Q_WEIGHTS.items())
    return round(q, 4), {
        "snr_db": round(snr_db, 2),
        "speech_ratio": round(speech_ratio, 4),
        "clipped_ratio": round(clipped, 5),
    }


# ---- features ----


def pause_features(mask: np.ndarray) -> dict[str, float]:
    f = FRAME_MS / 1000
    min_gap = math.ceil(MIN_PAUSE_S / f)
    # gaps inside speech only (leading and trailing silence are not pauses)
    idx = np.flatnonzero(mask)
    inner = mask[idx[0] : idx[-1] + 1] if idx.size else mask[:0]
    pauses = [g * f for g in runs(inner, False) if g >= min_gap]
    speech_runs = [r * f for r in runs(inner, True)]
    speech_s = float(mask.sum() * f)
    return {
        "pause_count": float(len(pauses)),
        "pause_mean_s": float(np.mean(pauses)) if pauses else 0.0,
        "pause_total_s": float(sum(pauses)),
        "pauses_per_min": float(len(pauses) / (speech_s / 60)) if speech_s else 0.0,
        "speech_run_mean_s": float(np.mean(speech_runs)) if speech_runs else 0.0,
    }


def egemaps(speech: np.ndarray) -> dict[str, float]:
    """The 88 eGeMAPS v02 functionals (pitch, loudness, jitter, shimmer, formants, HNR, ...)."""
    try:
        import opensmile
    except ImportError as exc:
        raise AudioUnavailable("opensmile is not installed") from exc
    smile = opensmile.Smile(
        feature_set=opensmile.FeatureSet.eGeMAPSv02, feature_level=opensmile.FeatureLevel.Functionals
    )
    row = smile.process_signal(speech, SR).iloc[0]
    return {f"egemaps_{k}": float(v) for k, v in row.items()}


def spectral(speech: np.ndarray) -> dict[str, float]:
    """MFCC 1 to 13 and spectral shape statistics (librosa)."""
    try:
        import librosa
    except ImportError as exc:
        raise AudioUnavailable("librosa is not installed") from exc
    out: dict[str, float] = {}
    mfcc = librosa.feature.mfcc(y=speech, sr=SR, n_mfcc=13)
    for i in range(13):
        out[f"mfcc{i + 1}_mean"] = float(mfcc[i].mean())
        out[f"mfcc{i + 1}_std"] = float(mfcc[i].std())
    for name, fn in (
        ("centroid", librosa.feature.spectral_centroid),
        ("bandwidth", librosa.feature.spectral_bandwidth),
        ("rolloff", librosa.feature.spectral_rolloff),
    ):
        v = fn(y=speech, sr=SR)[0]
        out[f"spectral_{name}_mean"], out[f"spectral_{name}_std"] = float(v.mean()), float(v.std())
    flat = librosa.feature.spectral_flatness(y=speech)[0]
    out["spectral_flatness_mean"] = float(flat.mean())
    out["zcr_mean"] = float(librosa.feature.zero_crossing_rate(speech)[0].mean())
    return out


def speech_only(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
    n = SR * FRAME_MS // 1000
    if not mask.any():
        return x[:0]
    return np.concatenate([x[i * n : (i + 1) * n] for i in np.flatnonzero(mask)])


def _finite(d: dict[str, float]) -> dict[str, float]:
    """JSON-safe: NaN or infinity (e.g. no voiced frames) becomes 0.0; values are rounded."""
    return {k: (round(v, 6) if math.isfinite(v) else 0.0) for k, v in d.items()}


# ---- one recording ----


def analyze_signal(x: np.ndarray, q_min: float, min_speech_s: float) -> AudioAnalysis:
    x = preprocess(x)
    mask = speech_mask(x)
    speech_s = round(float(mask.sum() * FRAME_MS / 1000), 2)
    q, parts = quality(x, mask)
    valid = q >= q_min and speech_s >= min_speech_s
    features: dict[str, float] = {}
    if valid:  # features only from recordings that pass the quality rules (03 §7.1)
        speech = speech_only(x, mask)
        features = _finite({**egemaps(speech), **spectral(speech), **pause_features(mask)})
    return AudioAnalysis(round(len(x) / SR, 2), speech_s, q, valid, parts, features)


def analyze(audio: bytes, q_min: float, min_speech_s: float) -> AudioAnalysis:
    return analyze_signal(decode(audio), q_min, min_speech_s)
