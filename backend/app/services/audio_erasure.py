"""Erasing a response's audio and recording it in the database (03 §8.3). Callers commit."""

from datetime import UTC, datetime

from app.models import Response
from app.services import audio_crypto


def erase_response_audio(response: Response) -> bool:
    """Returns True if there was audio to erase."""
    if response.audio_path is None:
        return False
    audio_crypto.erase(response.id, response.audio_path)
    response.audio_path = None
    response.audio_deleted_at = datetime.now(UTC)
    return True
