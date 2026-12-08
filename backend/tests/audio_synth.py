"""Synthetic test recordings for Mod-II tests (no real voices are used in tests)."""

import io
import wave

import numpy as np
from scipy.signal import lfilter

SR = 16_000


def _formant(x, f, bw):
    r = np.exp(-np.pi * bw / SR)
    a = [1, -2 * r * np.cos(2 * np.pi * f / SR), r * r]
    return lfilter([1 - r], a, x)


def voice_like(seconds=8.0, pause_every=2.0, pause_s=0.6, noise=0.003, gain=0.3, seed=0):
    """A vowel-like signal: a 110 to 140 Hz pulse train through three formants, in syllables,
    with a pause every `pause_every` seconds. webrtcvad hears it as speech."""
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    f0 = 125 + 15 * np.sin(2 * np.pi * 0.7 * t)
    phase = np.cumsum(f0) / SR
    pulses = (np.diff(np.floor(phase), prepend=0) > 0).astype(float)
    x = sum(_formant(pulses, f, bw) for f, bw in ((700, 90), (1200, 110), (2600, 160)))
    env = 0.6 + 0.4 * np.sin(2 * np.pi * 4 * t) ** 2  # syllable rhythm
    env[(t % pause_every) > (pause_every - pause_s)] = 0.0  # pauses
    x = x * env
    x = gain * x / (np.max(np.abs(x)) + 1e-9)
    return (x + noise * rng.standard_normal(n)).astype(np.float32)


def to_wav(x, sr=SR) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()
