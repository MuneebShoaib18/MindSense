"""Speech to text with a self-hosted Whisper model (Mod-I; 03 §7.1, D-52).

- Runs on the project server only (faster-whisper on CPU). No audio or text is sent to any
  third-party service. The model weights are downloaded once into WHISPER_MODEL_DIR.
- English only: language="en" is always forced.
- The decrypted recording stays in memory: it is decoded straight from bytes, so no plaintext
  audio is ever written to disk, logs or Celery messages (D-45).
- Only segments that pass the quality checks count as usable transcript text. The thresholds are
  Whisper's own defaults for now and are re-checked during validation (03 §7.1).
"""

import io
import logging
import threading
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

from app.core.config import get_settings

log = logging.getLogger(__name__)


class SttUnavailable(Exception):
    """The speech-to-text model could not be loaded (not installed, or weights not downloaded)."""


@dataclass(frozen=True)
class Segment:
    text: str
    avg_logprob: float
    no_speech_prob: float
    compression_ratio: float


class Transcriber(Protocol):
    def segments(self, audio: bytes) -> list[Segment]: ...


def usable_transcript(segments: list[Segment]) -> str:
    """Keep only segments that look like real, confidently recognized speech."""
    cfg = get_settings()
    kept = [
        s.text.strip()
        for s in segments
        if s.no_speech_prob < cfg.stt_max_no_speech_prob
        and s.avg_logprob > cfg.stt_min_avg_logprob
        and s.compression_ratio < cfg.stt_max_compression_ratio  # high ratio = repeated "hallucinated" text
    ]
    return " ".join(t for t in kept if t)


class WhisperTranscriber:
    def __init__(self) -> None:
        cfg = get_settings()
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise SttUnavailable("faster-whisper is not installed") from exc
        try:
            self._model = WhisperModel(
                cfg.whisper_model,
                device="cpu",
                compute_type="int8",
                download_root=cfg.whisper_model_dir,
                local_files_only=cfg.whisper_local_files_only,
            )
        except Exception as exc:  # missing weights, no network for the first download, bad path
            raise SttUnavailable(f"Whisper model {cfg.whisper_model!r} could not be loaded") from exc
        self._lock = threading.Lock()

    def segments(self, audio: bytes) -> list[Segment]:
        from faster_whisper import decode_audio

        samples = decode_audio(io.BytesIO(audio), sampling_rate=16000)  # in memory, mono 16 kHz
        with self._lock:
            segs, _ = self._model.transcribe(
                samples,
                language="en",
                task="transcribe",
                beam_size=1,
                vad_filter=True,
                condition_on_previous_text=False,
            )
            return [Segment(s.text, s.avg_logprob, s.no_speech_prob, s.compression_ratio) for s in segs]


_override: Transcriber | None = None


def set_transcriber(t: Transcriber | None) -> None:
    """Tests install a stand-in here; None restores the real model."""
    global _override
    _override = t


@lru_cache(maxsize=1)
def _whisper() -> WhisperTranscriber:
    return WhisperTranscriber()


def get_transcriber() -> Transcriber:
    if _override is not None:
        return _override
    if not get_settings().stt_enabled:
        raise SttUnavailable("speech to text is turned off (STT_ENABLED=false)")
    return _whisper()


def transcribe(audio: bytes) -> str:
    """Usable English transcript of one recording ("" if nothing usable was said)."""
    return usable_transcript(get_transcriber().segments(audio))
