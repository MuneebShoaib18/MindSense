# ml/

Model training and validation code lives here (Phases 5 to 7). Nothing in this folder is used yet.

Hard rules before any training (AGENTS.md rule 11, D-27, D-28, D-33):
- Depression and PTSD only. No anxiety model (anxiety comes from GAD-7).
- DAIC-WOZ only, and only after Gate G1 (data use agreement signed and access granted).
- EATD-Corpus is excluded from V1 training and validation.
- English only.
- Never commit dataset files, transcripts, audio or trained weights. `ml/data/` and `ml/models/` are git-ignored.
