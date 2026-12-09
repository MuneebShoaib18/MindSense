# Session Log

Append one entry per work session (newest at the bottom). Keep each entry short.

Template:
```
## YYYY-MM-DD · <who / which AI tool>
- Worked on: <SFR/UC IDs, module>
- Done: <what was completed>
- Decisions: <D-xx added, or "none">
- Next: <the next concrete step>
- Blockers: <none / description>
```

---

## 2026-12-04 · SRDS revision 1
- Worked on: the whole SRDS
- Done: applied 11 review changes (Participant/Counselor naming, user-perspective FRs, new class diagram and ERD, removed deployment and conventions)
- Decisions: D-08 to D-18
- Next: format alignment

## 2026-12-05 · SRDS v2 and memory pack
- Worked on: SRDS format (Craftra AI template), all diagrams, 5 new UI screens, this memory pack
- Done: SRDS v2 (56 pages); `AGENTS.md` and `docs/context/` created
- Decisions: D-19 to D-26
- Next: Phase 1 (repository, Docker Compose, Alembic schema for 7 tables, seed question bank); resolve Q1 to Q4 early
- Blockers: Q3 (DAIC-WOZ access status unknown)

## 2026-12-05 · Pre-development decisions (project owner)
- Worked on: scope and architecture decisions before development
- Done: recorded D-27 (Anxiety via GAD-7, no anxiety model in V1), D-28 (dataset access gate), D-29 (English only), D-30 (asynchronous screening), D-31 (7 wellbeing prompts with frequency answers, optional text and voice; not clinically scored)
- Decisions: D-27 to D-31; new open questions Q15 to Q19
- Next: Phase 1 setup; choose the job queue library (Q4); submit the dataset application(s); approve the schema additions (03 §5.1); confirm the GAD-7 level mapping (Q17); SRDS v2.1 update
- Blockers: model training blocked until Gate G1 (dataset access)

## 2026-12-05 (evening) · Finalized V1 decisions and design update
- Worked on: scope, questionnaires, ML rules, async architecture, schema, API, frontend states
- Done:
  - D-32 (GAD-7 categories), D-33 (EATD excluded), D-34 (PHQ-8, GAD-7, PC-PTSD-5, safety question, separate display), D-35 (Inconclusive on insufficient text), D-36 (Celery + Redis + Beat), D-37 (docs updated);
  - rewrote 03; added `docs/design/schema_v1.sql`, `api_contract_v1.md` and `frontend_result_states.md`;
  - updated 01, 02 (SFR changes, SFR-027 to SFR-033), 05, 06 and 07.
- Decisions: D-32 to D-37; resolved Q4, Q15, Q16, Q17, Q18; new Q20 to Q24
- Next: confirm Q20 to Q24; Phase 1 setup; submit the dataset application; SRDS v2.1 update
- Blockers: model training blocked until Gate G1

## 2026-12-05 (night) · Q20 to Q24 confirmed
- Worked on: questionnaire completion, safety question, PC-PTSD-5, audio erasure, counselor notifications
- Done:
  - D-38 to D-43;
  - updated the schema (per-questionnaire status and positive flags, safety status, notification columns), the API contract (skip endpoint, safety values, notifications, escalation policy), the frontend states (safety screen, transparency lines, counselor notifications), 03 §6 and §8.2 to §8.3, the security requirements, and SFR-034 and SFR-035.
- Decisions: D-38 to D-43; resolved Q20 to Q24
- Next: Phase 1 setup; submit the dataset application; SRDS v2.1 update
- Blockers: model training blocked until Gate G1

## 2026-12-05 (late night) · Pre-Phase-1 checks and Phase 1
- Worked on: the three pre-Phase-1 checks (notification withdrawal, audio erasure, emergency wording), then Phase 1.
- Done:
  - D-44 (withdraw unseen notifications, never resend), D-45 (RAM keystore, read-only containers, tmpfs scratch, no backups of audio or keys), D-46 (required "not monitored in real time" sentence, banned phrases); docs updated accordingly. Counselor notifications confirmed in-app only (no email or SMS).
  - Phase 1 code: `backend/` (FastAPI health endpoint, config, DB session, Argon2id hashing, 7 SQLAlchemy models with CHECK constraints, Alembic `0001` and `0002`, admin bootstrap, Celery app with `system.ping` and the hourly `cleanup.delete_expired_audio` stub), `frontend/` placeholder, `ml/` README, `docker-compose.yml`, `.env.example`, `scripts/make_secrets.sh`, CI workflow.
  - Verified PHQ-8, GAD-7 and PC-PTSD-5 wording against published sources (`docs/design/instrument_sources.md`).
  - 40 tests pass on PostgreSQL 16 (migrations, models match migrations, no key column, seed counts and wording, 20+ constraint tests, health, worker, Celery settings, Argon2id, safety texts). A real Celery worker and Beat ran against Redis.
- Decisions: D-47 (implementation choices)
- Next: run `docker compose up` on a team machine; Phase 2 (accounts, consent, sharing); submit the dataset application; SRDS v2.1 update
- Blockers: model training blocked until Gate G1; Docker not yet tried on a real host


## 2026-12-05 · Phase 2 backend
- Worked on: accounts, roles, consent and admin (UC-01, UC-02, UC-03, UC-09).
- Done:
  - `backend/app/api/`: error format, auth guards, schemas; routes `auth` (register, login, logout, me), `privacy` (consent, link, sharing, delete account), `admin` (list, approve, reject, activate, deactivate).
  - `app/core/tokens.py` (JWT); `app/services/notifications.py` (D-44 withdraw and revoke, UNDELIVERABLE on counselor deactivation or deletion).
  - Migration `0003` adds `users.token_version`; `jwt_secret` Docker secret added to compose and `scripts/make_secrets.sh`.
  - 37 new tests (77 total) on PostgreSQL 16, including the D-44 notification rules.
- Decisions: D-48
- Next: Phase 2 frontend; decide on login rate limiting; then Phase 3
- Blockers: model training blocked until Gate G1; Docker not yet tried on a real host

## 2026-12-05 · Phase 2 frontend
- Worked on: screens 1 to 4 and 9 (Login, Sign Up, Participant Dashboard, Consent & Privacy, Admin), plus a Counselor Dashboard shell.
- Done:
  - `frontend/src/`: `api.ts` (client, error shape, token), `auth.tsx` (session context), `components/` (Layout with role nav, Toggle, SupportNotice with D-46 texts), `pages/`, `styles.css` (from the mock-ups).
  - `GET /auth/me` returns the counselor's `inviteCode`; test added.
  - Checked end to end in Chromium against the real API: counselor sign-up, pending login, admin approval, invite code, participant sign-up, consent, linking, sharing off, logout, role guards, account deletion, mobile layout.
- Decisions: D-49; resolved Q13
- Next: Phase 3 (check-in capture)
- Blockers: model training blocked until Gate G1; Docker not yet tried on a real host

## 2026-12-06 · Fixes and visual redesign
- Done: the frontend dev proxy now defaults to localhost:8000; the JWT key works with no setup (Docker secret removed, BOM-tolerant, random in-memory fallback; D-48 updated); warm visual redesign of all Phase 2 screens (D-50), checked end to end in Chromium.
- Decisions: D-50
- Next: Phase 3 (check-in capture)

## 2026-12-06 · Phase 3: check-in capture
- Worked on: UC-04, UC-11 and a basic UC-05 report.
- Done:
  - Backend: `services/scoring.py`, `crisis.py`, `audio_crypto.py`, `audio_erasure.py`, `notifications.decide`; routes `checkins` and `results`; `worker/dispatch.py`; real `screening.screen_session` and `cleanup.delete_expired_audio`; account deletion erases audio; migration `0004`.
  - Dockerfile reads dependencies from `pyproject.toml` (fixes the missing `pyjwt` in Docker).
  - Frontend: check-in flow (mode choice, wellbeing with voice recorder or typing, questionnaires with skip, PC-PTSD-5 exposure gate, safety question, review), crisis panel, Analyzing screen with polling, report page.
  - 65 new tests (143 total), including audio erasure verification; full voice check-in run in Chromium with a fake microphone and a real worker.
  - Opened PR MuneebShoaib18/MindSense#1 for Phase 2.
- Decisions: D-51
- Next: crisis lexicon review (Q7); counselor dashboard and notifications; history, trends and PDF; dataset application
- Blockers: model training blocked until Gate G1

## 2026-12-08 · Phase 4 (pre-G1): speech to text and text preparation
- Worked on: Mod-I, 03 §7.1 and §7.2
- Done:
  - `services/stt.py` (faster-whisper, English, in-memory decoding, segment quality checks), `services/text_prep.py` (cleaning, word count, sufficiency rule).
  - Screening job transcribes voice answers, runs the crisis lexicon on transcripts and applies the sufficiency rule.
  - Worker gets a `whisper_models` volume; settings and `.env.example` updated; `av<16` pinned.
  - `ml/text/prepare_daicwoz.py`, checked on fake data only.
  - 16 new tests (159 total). The real Whisper model was not run here (model download blocked in this environment); decoding WebM and WAV from memory was checked.
- Decisions: D-52
- Next: Phase 5 pre-G1 (audio preprocessing and features) or Phases 7 and 8; dataset application
- Blockers: model training blocked until Gate G1

## 2026-12-08 · UI restyle (D-53)
- Applied the "Dusk Garden" theme to the real Phase 4 frontend (all pages share `styles.css`) and cut page text; restyled the HTML mock-ups and PNGs.
- An earlier preview with sample data (branch `claude/serene-thompson-4md5fq`, built on Phase 1 by mistake) was superseded; that branch now carries the Phase 4 code plus this restyle.
- No backend, API, safety wording or check-in logic changed.

## 2026-12-08 · Phase 5 pre-G1 (D-54)
- Added `backend/app/services/audio_intel.py`: in-memory decoding, webrtcvad speech detection, quality score Q, eGeMAPS + spectral + pause features; wired into the screening task beside speech to text; migration `0005` adds 4 columns to `responses`.
- 15 new tests with synthetic signals; 174 tests pass on PostgreSQL 16.
- Next: DAIC-WOZ audio feature extraction script for after G1; check the Docker image builds with the new audio libraries.

## 2026-12-09: SRDS v2.1 draft
- Made `docs/srds/MindSense_SRDS_v2.1.docx` (tracked changes) for the adaptive assessment spec. See D-55. Still to do: fully dressed UC-12/UC-13, UC-04 rewrite, redraw diagrams, supervisor approval.
