# AGENTS.md: MindSense (read this first)

This file is the entry point for any AI assistant or new developer working on MindSense.
Read it fully, then read the files in `docs/context/` in numbered order before writing code.

## 1. What MindSense is (one paragraph)

MindSense is a web-based **preliminary mental health screening** system for **adults (18+)**, in **English only**.
In each check-in, a Participant:
- answers **7 wellbeing prompts** (a frequency answer, plus an optional typed and/or spoken answer); these are **never clinically scored**;
- completes the validated questionnaires **PHQ-8** (depression), **GAD-7** (anxiety) and **PC-PTSD-5** (PTSD);
- answers a separate **safety question**.

From the typed answers and the voice (transcript and acoustic features), ML models produce a **preliminary AI estimate**
(Low / Moderate / High / **Inconclusive**) for **Depression and PTSD only**. In V1, anxiety comes **only** from the GAD-7.
Questionnaire scores and AI estimates are shown in **separate sections and never combined**. Each AI estimate shows its top 3 reasons.
Crisis helplines appear immediately when needed. A verified **Counselor** sees results only when the
Participant turns sharing on. An **Admin** manages accounts but never sees screening data.
**It is NOT a diagnostic tool**, and every result screen and PDF must say so.

- Final Year Project (BS Computer Science), COMSATS University Islamabad, Wah Campus, session 2023-2027
- Team: Muneeb Shoaib Bajwa (FA23-BCS-080), Saad Zaffar Laghari (FA23-BCS-169)
- Supervisor: Ms. Samra Siddiqui

## 2. Current status (update this line every session)

> **As of 2026-12-08 (Phase 5, pre-G1 part):** V1 design is **finalized** in decisions D-27 to D-46 (`docs/context/04_DECISION_LOG.md`);
> implementation choices are D-47 to D-54. The current design is in `docs/context/03_ARCHITECTURE_AND_DESIGN.md` and `docs/design/`;
> these **override SRDS v2** until the SRDS v2.1 update.
> **Phases 1 to 3 are done; Phases 4 and 5 are done up to Gate G1:** Whisper speech to text, text cleaning and the sufficiency rule (Mod-I);
> in-memory audio decoding, webrtcvad speech detection, quality score Q (placeholder weights), eGeMAPS, MFCC/spectral and pause
> features stored per recording (Mod-II, D-54). UI uses the "Dusk Garden" theme (D-53). 174 passing tests.
> AI estimates stay INCONCLUSIVE (`MODEL_UNAVAILABLE` or `INSUFFICIENT_TEXT`) until models exist; audio features change no result yet.
> **Model training is blocked** until dataset access is confirmed (Gate G1, D-28). The crisis lexicon is provisional (Q7).
> Next step: DAIC-WOZ audio feature extraction script (ready for G1), Phases 7 and 8 work that needs no models; and the dataset application.

## 3. Source of truth and file map

| File | What it contains |
|---|---|
| `docs/srds/MindSense_SRDS_v2.pdf` | The approved requirements and design document. **Authoritative.** |
| `docs/context/01_PROJECT_OVERVIEW.md` | Problem, goals, users, scope, team and module ownership |
| `docs/context/02_REQUIREMENTS.md` | All 26 functional requirements (SFR), 11 use cases, NFRs, traceability |
| `docs/context/03_ARCHITECTURE_AND_DESIGN.md` | **Current V1 design:** scope, services, data model changes, questionnaires, ML rules, async workflow, alerts, audio retention |
| `docs/design/schema_v1.sql` | Target PostgreSQL schema (7 tables) |
| `docs/design/api_contract_v1.md` | REST endpoints and payloads |
| `docs/design/frontend_result_states.md` | Check-in, processing and report UI states |
| `docs/context/04_DECISION_LOG.md` | Every decision with date, reason and alternatives (ADR style) |
| `docs/context/05_STATUS_AND_ROADMAP.md` | What is done, what is left, phase plan with owners |
| `docs/context/06_OPEN_QUESTIONS_AND_RISKS.md` | Undecided items and risks; check before making assumptions |
| `docs/context/07_GLOSSARY_AND_CONVENTIONS.md` | Terms, naming rules, writing rules, code conventions |
| `docs/context/SESSION_LOG.md` | Short log of each work session; **append to it at the end of every session** |
| `docs/design/instrument_sources.md` | Where each questionnaire's exact wording came from, and when it was checked |
| `backend/app/models/` | SQLAlchemy models: **source of truth for the schema since Phase 1** (D-47) |
| `backend/app/seed/instruments.py` | All item wording (wellbeing prompts, PHQ-8, GAD-7, PC-PTSD-5, safety question) |
| `backend/alembic/versions/` | Database migrations (structure and seed data) |
| `backend/tests/` | Tests; run with `pytest` against a real PostgreSQL (see README.md) |
| `docker-compose.yml` | The six services and the audio protections (D-45) |

If the SRDS and these notes disagree, the SRDS wins, unless a newer entry in
`04_DECISION_LOG.md` explicitly changes it.

## 4. Hard rules (do not break)

1. **Roles are exactly:** `Participant`, `Counselor`, `Admin` (plus the internal `System` actor).
   Never use the words "Student" or "Professional" anywhere (code, UI, docs). The team decided this on 2026-12-04.
2. **Non-diagnostic language:** say "screening", "risk level" and "preliminary". Never say "diagnosis" except in "not a medical diagnosis".
3. **Privacy:**
   - A counselor reads a participant's data only if `consents.sharing_enabled = TRUE` for that pair. Check this on the server for every request.
   - An admin can never read answers, audio, results, explanation factors or counselor notes.
   - Raw audio uses **per-file encryption** and **cryptographic erasure** within 24 hours (key destroyed, then file deleted).
   - Keys live **only in the RAM keystore**, never in PostgreSQL or backups (D-45).
   - No plaintext audio on persistent disk, in backups, in logs or in Celery messages. Containers are read-only, with `TMPDIR` on tmpfs (D-42, D-45).
   - **Counselor notifications** (including crisis) are in-app only, and created **only** when `sharing_enabled = TRUE` and the linked counselor is ACTIVE. Never bypass this (D-43).
   - Sharing off withdraws unseen notifications; seen ones cannot be recalled. Re-enabling sharing **never resends** (D-44).
4. **Safety:**
   - Crisis answers (safety Yes, crisis words) **always** show on-screen support guidance and helplines immediately, whatever the sharing setting.
   - Alert reasons are always computed. A counselor is notified only under the consent rule above.
   - Disclose the escalation policy. Always say "MindSense is not monitored in real time. No counselor or emergency team is automatically alerted to respond." Never imply monitoring or a response, and never use the banned phrases in D-46.
   - The safety question is **optional** (No / Yes / Prefer not to answer). Unanswered or declined gives **UNKNOWN**, never Safe or Low.
   - The safety question is not a validated risk assessment, and nothing may claim it establishes safety (D-38, D-40).
   - Weak signal or not enough text gives **Inconclusive**, never Low.
   - A session becomes `FAILED` only for system errors after retries, with no partial result. Insufficient text is **not** a failure.
5. **Adults only:** registration requires an 18+ confirmation.
6. **Self-hosted AI:** all models run on the project server. Never send answers or audio to third-party AI APIs.
7. **Data model:** 7 tables only (`docs/design/schema_v1.sql`; columns may be added, not tables). There is **no** `CounselorLink` table and **no** `CounselorNote` table. The team removed them on 2026-12-04.
8. **English only (D-29):** the UI, check-in prompts, typed responses, voice responses and reports are all in English. Do not add Urdu, Roman Urdu or any multilingual support in the FYP scope. Run Whisper with `language="en"`.
9. **Questionnaires (D-32, D-34):**
   - PHQ-8 (0 to 24; Minimal, Mild, Moderate, Moderately severe, Severe).
   - GAD-7 (0 to 21; Minimal, Mild, Moderate, Severe; 10 or above is a positive screen).
   - PC-PTSD-5 (0 to 5; 4 is an initial reference threshold, subject to population validation).
   - Each questionnaire is skippable as a whole and processed independently. **Partial answers are never scored** (SCORED, SKIPPED or INCOMPLETE).
   - The category and the positive-screen flag are stored separately (D-38, D-39).
   - PC-PTSD-5: keep the exposure gate (No gives score 0), use a configurable cut-off, and state its limitation wherever it is shown (D-41).
   - Use the exact published wording with attribution, score deterministically, and never call categories or positive screens diagnoses. PCL-5 is future only.
10. **Separation (D-34):** never combine or average questionnaire scores with ML estimates. Show them in separate sections, in the UI, the PDF and the trend charts.
11. **ML scope (D-27, D-35):**
    - ML covers Depression and PTSD only. There is no anxiety model in V1.
    - If there is not enough usable text (typed or transcript), both ML estimates are **INCONCLUSIVE**, and INCONCLUSIVE is **never Low**.
    - The minimum text length is set by validation, not invented.
    - Wellbeing frequency answers and questionnaire answers are **never** ML inputs or clinical scores (D-31).
12. **Async processing (D-30, D-36):**
    - Submit returns **202**. The Celery task `screening.screen_session` runs the pipeline with Redis as the broker.
    - Status is kept in PostgreSQL; the client polls `GET /checkins/{id}/status`.
    - Tasks must be **idempotent**, with retries.
    - Celery Beat runs the hourly secure audio cleanup. Never run ML inside an HTTP request.
13. **Data and validation (D-28, D-33):**
    - No model training until dataset access is confirmed.
    - DAIC-WOZ only; **EATD-Corpus is excluded** and must never support a validation claim.
14. **Crisis safety:** when the safety answer is Yes or crisis words are found, the API returns `crisis: true` and the UI shows helplines **immediately**, without waiting for the job and regardless of sharing.
15. **Documentation writing style (for any SRDS or report edits):**
   - Simple, easy English.
   - No em dashes; write "5 to 10", not "5–10".
   - Justified text, Heading 1 at 14 pt and Heading 2 at 12 pt.
   - Requirements are written from the **user's perspective**.

## 5. How to work on this project (protocol for AI tools)

1. Read this file and `docs/context/` before proposing changes.
2. Check `06_OPEN_QUESTIONS_AND_RISKS.md`. If your task touches an open question, ask the team instead of guessing.
3. Keep requirement IDs (`SFR-xxx`) and use case IDs (`UC-xx`) in commit messages, PR titles and code comments where useful.
4. When a decision is made, add an entry to `04_DECISION_LOG.md` (date, decision, reason, alternatives, impact).
5. At the end of each session:
   - update the status line in section 2 above;
   - update the tables in `05_STATUS_AND_ROADMAP.md`;
   - append a short entry to `SESSION_LOG.md`.
