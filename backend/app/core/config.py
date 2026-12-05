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

    # Questionnaire settings (D-39, D-41)
    phq8_positive_cutoff: int = 10  # fixed by D-39
    gad7_positive_cutoff: int = 10  # fixed by D-32
    pcptsd5_cutoff: int = 4  # configurable research cut-off (D-41)

    # ML text sufficiency (D-35). Placeholder until set by validation; never report results before then.
    nlp_min_words: int | None = None

    # Audio (D-42, D-45)
    audio_store_dir: str = "/data/audio_store"  # encrypted files only
    audio_keys_dir: str = "/data/audio_keys"  # RAM keystore (tmpfs)
    audio_kek_file: str = "/run/secrets/audio_kek"
    audio_retention_hours: int = 24

    # Fixed safety texts (D-46). Kept in one place so every surface uses identical wording.
    disclaimer_text: str = "MindSense provides preliminary screening only. It is not a medical diagnosis."
    not_monitored_text: str = (
        "MindSense is not monitored in real time. No counselor or emergency team is "
        "automatically alerted to respond. If you are in danger, call 1122 now."
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
