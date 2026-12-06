"""Crisis-language check on typed text and transcripts (03 §8.1, D-43).

PROVISIONAL LIST (open question Q7): these phrases are a starting point chosen to err on the side
of showing support. They must be reviewed with the supervisor or a counselor before release.
A match only ever shows support guidance and helplines and adds the CRISIS_LANGUAGE alert reason;
it never blocks the participant. Matched text is never logged.
"""

import re

CRISIS_PHRASES = [
    "kill myself",
    "killing myself",
    "end my life",
    "ending my life",
    "take my own life",
    "taking my own life",
    "suicide",
    "suicidal",
    "want to die",
    "wanna die",
    "wish i was dead",
    "wish i were dead",
    "better off dead",
    "no reason to live",
    "nothing to live for",
    "hurt myself",
    "hurting myself",
    "harm myself",
    "self harm",
    "self-harm",
    "cut myself",
    "cutting myself",
    "overdose",
    "not want to be alive",
    "don't want to be alive",
    "dont want to be alive",
    "don't want to live",
    "dont want to live",
]

_PATTERN = re.compile(r"\b(?:" + "|".join(re.escape(p) for p in CRISIS_PHRASES) + r")\b")


def has_crisis_language(text: str | None) -> bool:
    if not text:
        return False
    normalised = re.sub(r"\s+", " ", text.lower().replace("’", "'"))
    return _PATTERN.search(normalised) is not None
