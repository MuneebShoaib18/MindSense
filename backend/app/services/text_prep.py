"""Text cleaning and the text sufficiency rule (Mod-I; 03 §7.2, D-35).

Cleaning is deliberately light: the text models are trained on interview transcripts, so the input
must stay close to what the person said. We only normalize characters and spacing and remove the
non-speech tags that speech-to-text adds (such as "[BLANK_AUDIO]" or "(music)").
"""

import re
import unicodedata
from dataclasses import dataclass

from app.models.enums import TextSource

_TAGS = re.compile(r"\[[^\]]{0,40}\]|\((?:music|laughs?|laughter|silence|noise|inaudible|applause|coughs?)\)", re.I)
_SPACE = re.compile(r"\s+")
_WORD = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?")


def clean(text: str | None) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = _TAGS.sub(" ", text)
    return _SPACE.sub(" ", text).strip()


def word_count(text: str) -> int:
    return len(_WORD.findall(text))


@dataclass(frozen=True)
class Sufficiency:
    usable_text: str
    source: TextSource
    words: int
    sufficient: bool


def check_sufficiency(typed: list[str], transcripts: list[str], min_words: int) -> Sufficiency:
    """usable_text = typed text + usable transcript text (03 §7.2). Below min_words the AI estimates
    must be INCONCLUSIVE with reason INSUFFICIENT_TEXT, never Low."""
    t = [c for c in map(clean, typed) if c]
    s = [c for c in map(clean, transcripts) if c]
    usable = " ".join(t + s)
    source = TextSource.BOTH if t and s else TextSource.TYPED if t else TextSource.TRANSCRIPT if s else TextSource.NONE
    words = word_count(usable)
    return Sufficiency(usable, source, words, words >= min_words)
