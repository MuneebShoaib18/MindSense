"""Prepare DAIC-WOZ transcripts for the text models (Phase 4, Mod-I; D-52).

RUN ONLY AFTER GATE G1 (D-28): the dataset may only be used once the data use agreement is signed
and access is granted. DAIC-WOZ only; EATD-Corpus is excluded (D-33). Output goes to ml/data/,
which is git-ignored: never commit transcripts or labels.

Input layout (as distributed):
    <root>/<id>_P/<id>_TRANSCRIPT.csv      tab-separated: start_time, stop_time, speaker, value
    train / dev / test split CSVs           Participant_ID, PHQ8_Binary, PHQ8_Score, ...
    optional PTSD label CSV                 Participant_ID plus a binary PTSD column (from PCL-C)

Output: one JSON line per participant:
    {"id", "split", "text", "words", "phq8_binary", "phq8_score", "ptsd_binary"}

Only the participant's own words are kept (the interviewer's lines are dropped), in the same
light cleaning as the app, so training text looks like what the app sends to the model.

Usage:
    python ml/text/prepare_daicwoz.py --root /path/to/daic --train train_split.csv \
        --dev dev_split.csv --test test_split.csv [--ptsd ptsd_labels.csv --ptsd-column PTSD_Binary] \
        --out ml/data/daicwoz_text.jsonl
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

# Annotation tags in the transcripts, e.g. <laughter>, <sigh>, [scrubbed_entry]
_TAGS = re.compile(r"<[^>]{0,40}>|\[[^\]]{0,40}\]")
_SPACE = re.compile(r"\s+")
_WORD = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?")


def clean(text: str) -> str:
    return _SPACE.sub(" ", _TAGS.sub(" ", text)).strip()


def participant_text(transcript: Path) -> str:
    with transcript.open(newline="", encoding="utf-8") as f:
        rows = csv.DictReader(f, delimiter="\t")
        parts = [clean(r.get("value") or "") for r in rows if (r.get("speaker") or "").strip().lower() == "participant"]
    return " ".join(p for p in parts if p)


def read_labels(path: Path) -> dict[str, dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return {str(int(float(r["Participant_ID"]))): r for r in csv.DictReader(f)}


def truncate(text: str, n_words: int) -> str:
    """For the NLP_MIN_WORDS experiment (03 §7.3): keep the first n words."""
    return " ".join(text.split()[:n_words])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--train", type=Path, required=True)
    ap.add_argument("--dev", type=Path, required=True)
    ap.add_argument("--test", type=Path, required=True)
    ap.add_argument("--ptsd", type=Path)
    ap.add_argument("--ptsd-column", default="PTSD_Binary")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    ptsd = read_labels(a.ptsd) if a.ptsd else {}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    counts, missing = {}, []
    with a.out.open("w", encoding="utf-8") as out:
        for split, path in (("train", a.train), ("dev", a.dev), ("test", a.test)):
            for pid, row in read_labels(path).items():
                t = a.root / f"{pid}_P" / f"{pid}_TRANSCRIPT.csv"
                if not t.is_file():
                    missing.append(pid)
                    continue
                text = participant_text(t)
                p = ptsd.get(pid, {}).get(a.ptsd_column)
                rec = {
                    "id": pid,
                    "split": split,
                    "text": text,
                    "words": len(_WORD.findall(text)),
                    "phq8_binary": int(float(row["PHQ8_Binary"])) if row.get("PHQ8_Binary") not in (None, "") else None,
                    "phq8_score": int(float(row["PHQ8_Score"])) if row.get("PHQ8_Score") not in (None, "") else None,
                    "ptsd_binary": int(float(p)) if p not in (None, "") else None,
                }
                out.write(json.dumps(rec) + "\n")
                counts[split] = counts.get(split, 0) + 1
    print(f"wrote {a.out}: {counts}; missing transcripts: {len(missing)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
