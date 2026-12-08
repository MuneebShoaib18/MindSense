"""Application settings.

All settings come from environment variables (see `.env.example`), so the same code runs
on a laptop, in Docker and in tests. Secrets such as the audio key-encryption key are
never read from this file or committed to git (D-45).
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Core services
    database_url: str = "postgresql+psycopg://mindsense:mindsense@localhost:5432/mindsense"
    redis_url: str = "redis://localhost:6379/0"

    # Authentication (D-48). The signing key comes from a Docker secret file, or JWT_SECRET in tests.
    jwt_secret: str | None = None
    jwt_secret_file: str = "/run/secrets/jwt_secret"
    jwt_expiry_minutes: int = 60

    # Consent (UC-03). Participants must accept this exact version; raise it when the policy wording changes.
    consent_policy_version: str = "1.0"

    # Questionnaire settings (D-39, D-41)
    phq8_positive_cutoff: int = 10  # fixed by D-39
    gad7_positive_cutoff: int = 10  # fixed by D-32
    pcptsd5_cutoff: int = 4  # configurable research cut-off (D-41)

    # ML text sufficiency (D-35). PLACEHOLDER (D-52): the real value is set by the text-length
    # experiment in 03 §7.3 after Gate G1. AI results must not be shown to real participants before then.
    nlp_min_words: int = 20

    # Speech to text (Mod-I, D-52): self-hosted Whisper, English only, CPU.
    stt_enabled: bool = True
    whisper_model: str = "base.en"
    whisper_model_dir: str = "/models/whisper"
    whisper_local_files_only: bool = False  # set true on a server with no internet once weights are in place
    # Segment quality checks (Whisper's own defaults); re-checked during validation (03 §7.1).
    stt_max_no_speech_prob: float = 0.6
    stt_min_avg_logprob: float = -1.0
    stt_max_compression_ratio: float = 2.4

    # Audio (D-42, D-45)
    audio_store_dir: str = "/data/audio_store"  # encrypted files only
    audio_keys_dir: str = "/data/audio_keys"  # RAM keystore (tmpfs)
    audio_kek_file: str = "/run/secrets/audio_kek"
    audio_retention_hours: int = 24
    # Audio Intelligence (Mod-II, D-54). Rejection rules from 03 §7.1.
    audio_analysis_enabled: bool = True
    audio_q_min: float = 0.45
    audio_min_speech_s: float = 5.0

    # Fixed safety texts (D-46). Kept in one place so every surface uses identical wording.
    disclaimer_text: str = "MindSense provides preliminary screening only. It is not a medical diagnosis."
    not_monitored_text: str = (
        "MindSense is not monitored in real time. No counselor or emergency team is "
        "automatically alerted to respond. If you are in danger, call 1122 now."
    )
    helplines: list[dict] = [
        {"name": "Umang Helpline", "phone": "0311-7786264"},  # re-verify before release (Q12)
        {"name": "Rescue", "phone": "1122"},
    ]
    safety_note_text: str = "The safety question is a support prompt, not a risk assessment."
    pcptsd5_limitation_text: str = (
        "This cut-off comes from research in other populations and may not apply to everyone."
    )
    escalation_policy_text: str = (
        "MindSense is not monitored in real time and is not an emergency service. No counselor or emergency "
        "team is automatically alerted to respond. If you share results with a linked counselor, an item is "
        "placed on their MindSense dashboard for crisis answers, positive questionnaire screens and High AI "
        "estimates, and they may not see it for some time. If you turn sharing off, no new items are placed "
        "and unseen items are withdrawn. If you are in danger, call 1122 now."
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
