# 05: Status and Roadmap

**Last updated:** 2026-12-05. Update the tables below at the end of every work session.

Status values: `Done` · `In progress` · `Not started` · `Blocked` (give the reason)

## 1. Documentation
| Item | Status | Notes |
|---|---|---|
| Project proposal (six modules) | Done | Approved before the SRDS |
| SRDS v1.0 | Done | 2026-11-25 |
| SRDS revision 1 (review feedback) | Done | 2026-12-04, decisions D-08 to D-18 |
| SRDS v2 (Craftra format) | Done | 2026-12-05, decisions D-19 to D-25. File: `docs/srds/MindSense_SRDS_v2.pdf` |
| UI mock-ups (9 screens) | Done | 4 from SRDS v1, 5 new (`docs/ui-mockups/`) |
| Project memory pack | Done | 2026-12-05 |
| Ethics / consent form wording review | Not started | See Q11 |
| Design docs updated for D-32 to D-43 | Done | 2026-12-05: `03`, `docs/design/schema_v1.sql`, `api_contract_v1.md`, `frontend_result_states.md` |
| SRDS v2.1 update for D-27 to D-43 | Not started | Questionnaires (PHQ-8, GAD-7, PC-PTSD-5, optional safety question with UNKNOWN status), consent-gated notifications and escalation policy, cryptographic erasure, PC-PTSD-5 limitation, SFR-034 and SFR-035, ML for Depression and PTSD only, Inconclusive rule, Celery and Redis, English only, SFR changes and SFR-027 to SFR-033 (see 02), updated ERD, class diagram and sequence diagrams |
| Dataset application(s) submitted | **Not started / unknown** | Required by D-28; record the submission date here |
| Dataset access confirmed (Gate G1) | **Blocked** | No model training until the data is received and verified |

## 2. Development: module progress
| Module | Owner | Status | Done when |
|---|---|---|---|
| Mod-IV Backend, DB, Auth | Saad | In progress (Phase 1 done; Phase 2 backend done: auth with JWT and role guards, consent, invite linking, sharing toggle with D-44 rules, admin console API, account deletion) | All `/api/v1` routes in 03 §6 work with role and sharing checks, Alembic schema for 7 tables, PDF generation, audio deletion job |
| Mod-V Frontend | Muneeb | In progress (Phase 2 done: Login, Sign Up, Participant Dashboard shell, Consent & Privacy, Counselor Dashboard shell, Admin console; D-49) | All 9 screens built and wired to the API; voice recorder with 5 to 120 s limits and typed fallback |
| Mod-I Text Intelligence | Saad | In progress (D-52: Whisper STT, text cleaning, sufficiency rule with placeholder, crisis check on transcripts, DAIC-WOZ preparation script; models wait for Gate G1) | Whisper STT (English), crisis lexicon, text sufficiency checker, text models for **Depression and PTSD** with validation metrics, `NLP_MIN_WORDS` set by validation (03 §7.3) |
| Mod-II Audio Intelligence | Muneeb | In progress (pre-G1 done, D-54: decoding, VAD, quality score Q, eGeMAPS/spectral/pause features stored per recording; models after G1) | Preprocessing, VAD, quality score Q, eGeMAPS features, audio models for **Depression and PTSD** |
| Mod-III Fusion | Joint | Not started | Weighted fusion, text-only fallback, Platt calibrators for Depression and PTSD; confidence, levels and the Inconclusive rules (03 §7) |
| QuestionnaireScorer (Mod-IV) | Saad | Done (D-51; boundary tests) | Independent SCORED, SKIPPED or INCOMPLETE handling; totals, categories and separate positive flags; configurable PC-PTSD-5 cut-off; safety status; unit tests on every boundary value (03 §6) |
| NotificationService (Mod-IV) | Saad | In progress (decide and D-44 status changes done; counselor notifications endpoint in a later phase) | Consent-gated decision, status changes (SEEN, REVIEWED, WITHDRAWN, UNDELIVERABLE), counselor notifications endpoint; tests proving no notification without sharing (03 §8.2) |
| AudioCrypto and cleanup (Mod-IV) | Saad | Done (D-51; erasure verification tests; read-only container test still to run on a Docker host) | Per-file envelope encryption, tmpfs-only plaintext, hourly cryptographic erasure, backup exclusion (03 §8.3) |
| Mod-VI Explainability and Trends | Joint | Not started | Top 3 SHAP phrases per condition, moving average, notable-change flag |
| Testing and evaluation | Joint | Not started | Unit and integration tests, model metrics report, SUS ≥ 70 study, performance tests |
| Deployment | Joint | Not started | Docker Compose stack runs on the target server with HTTPS |

## 3. Roadmap (phase order; dates to be set by the team)
The order follows the dependencies: the platform first, then the AI, then integration.

**Phase 1: Foundations** · **Done 2026-12-05** (see D-47 and SESSION_LOG). Remaining from this phase: run `docker compose up` on a team machine once (Docker was not available where the code was written; the compose file was checked for structure only), and submit the dataset application.
- Monorepo (`frontend/`, `backend/`, `ml/`), Docker Compose (api, worker, queue broker, db, web), `.env.example`, linting and formatting, CI running tests.
- Celery + Redis + Celery Beat services; a "hello" task (`system.ping`) running end to end and reaching PostgreSQL (D-36).
- D-45 container hardening: read-only root filesystem for api, worker and beat; `/scratch` tmpfs as `TMPDIR`; `audio_keys` tmpfs volume; KEK Docker secret; core dumps off.
- SQLAlchemy models and an Alembic migration from `docs/design/schema_v1.sql`. Seed data: the 7 wellbeing prompts, PHQ-8, GAD-7 and PC-PTSD-5 items (exact published wording), the safety question (D-40) and one admin user (created by `app.seed.create_admin`, D-47).
- **In parallel:** submit the dataset application(s) (D-28).
- Copy this memory pack into the repo root.

**Phase 2: Accounts, roles and consent (UC-01, 02, 03, 09)** · **Done 2026-12-05** (backend D-48, 77 tests; frontend D-49, checked end to end with Playwright).
- Register, login and logout with JWT and role guards; counselor PENDING flow; admin approve or reject (creates the invite code); activate or deactivate.
- Consent, invite-code linking, sharing toggle, account deletion with cascade.
- Frontend: Login, Sign Up, Dashboard shell, Consent & Privacy, Admin console.

**Phase 3: Check-in capture (UC-04, 11)** · **Done 2026-12-06** (D-51; 143 tests; end to end with a real Celery worker). Still open: the crisis lexicon review (Q7) and the Docker-host checks (read-only filesystem, restart loses keys).
- Session lifecycle (state machine in 03 §9); frequency answers; optional typed answers; questionnaire sections and safety question; audio upload with validation (type, 5 to 120 s, 10 MB or less); encrypted audio store; hourly 24 h deletion job.
- Submit returns 202 and enqueues the job; status polling endpoint (D-30).
- Frontend: check-in screens, questionnaire forms, crisis panel, and the "Analyzing..." status screen (`frontend_result_states.md` §1 and §2).
- Per-file audio encryption (AudioCrypto with the RAM keystore) and the hourly `cleanup.delete_expired_audio` with cryptographic erasure (03 §8.3).
- AudioCrypto verification tests from 03 §8.3: after erasure the key entry is gone and the old encrypted file cannot be decrypted; no plaintext audio remains in `/scratch` after processing or after a failure; nothing is written outside `/scratch`, `audio_store` and `audio_keys`; a restart with pending voice sessions marks them `FAILED` with `AUDIO_KEY_LOST`.
- QuestionnaireScorer, NotificationService, the immediate `crisis` flag and the escalation-policy text can be built and tested here, because they need no dataset.

**Gate G1: dataset access confirmed (D-28).** Phases 4 to 6 may only train models after this gate is passed.

**Phase 4: Text Intelligence (Mod-I)** · **Pre-G1 part done 2026-12-08** (D-52; 159 tests). Remaining after G1: dataset preparation run, model fine-tuning and evaluation, the NLP_MIN_WORDS experiment.
- Whisper integration (English); text cleaning; crisis lexicon and tests (these can start before G1). Dataset preparation (DAIC-WOZ only; EATD excluded, D-33); fine-tune and evaluate the Depression and PTSD text models; run the text-length experiment to set `NLP_MIN_WORDS` (after G1).

**Phase 5: Audio Intelligence (Mod-II)**
- FFmpeg conversion, VAD, quality score; openSMILE eGeMAPS and librosa features (these can start before G1). Train and evaluate the Depression and PTSD audio models (after G1).

**Phase 6: Fusion and calibration (Mod-III)**
- Choose the fusion weights on validation data; fit Platt calibrators; implement the confidence and risk rules exactly as in 03 §8; unit tests for every rule.

**Phase 7: Results, explanations, trends, PDF (UC-05, 06, 10; Mod-VI)**
- Full `screening.screen_session` task (03 §8.1) with idempotency and retries; SHAP factors for Depression and PTSD; report with separate questionnaire and AI sections; History with separate trend charts; ReportLab PDF (`frontend_result_states.md` §3 to §6).

**Phase 8: Counselor features (UC-07, 08)**
- Notifications list (crisis first; marks items SEEN), cases list, case view, Mark Reviewed, notes; participant-side notification status lines; strict sharing checks on every request (D-43).
- D-44 changes: sharing off moves `AWAITING_COUNSELOR` to `WITHDRAWN` and sets `notification_access_revoked_at` on `SEEN` items (access ends at once; seen items cannot be recalled); re-enabling sharing never resends; a newly linked counselor gets no old notifications. Tests for each.
- D-46 wording on every participant and counselor screen; a test that scans UI strings for the banned phrases.

**Phase 9: Testing and evaluation**
- Unit tests (scorer boundaries: PHQ-8 4/5/9/10/14/15/19/20, GAD-7 4/5/9/10/14/15, PC-PTSD-5 3/4, exposure No gives 0; Inconclusive never Low; partial questionnaires never scored; UNKNOWN safety never shown as safe), notification tests (no notification without sharing or with an inactive counselor; WITHDRAWN and UNDELIVERABLE changes), a check that no plaintext audio remains after processing or erasure, integration tests, role and privacy tests (counselor without sharing gets 403; admin cannot read screening data), and task tests (idempotency, retry, stale sessions).
- Model report (Macro-F1, ROC-AUC, ECE); performance tests (text ≤ 5 s, voice ≤ 60 s CPU, 20 users); usability study (SUS ≥ 70).

**Phase 10: Deployment and final documentation**
- HTTPS deployment, demo data, user guide, final report, and SRDS updates if the design changed (log each change in 04).

## 4. Definition of done for any feature
- Linked to its SFR and UC IDs.
- Tests cover the normal flow and the exception flows listed in 02 §2.
- Role and sharing checks are enforced on the server.
- No banned terms in the UI ("Student", "Professional", "diagnosis" outside the disclaimer).
- Questionnaire scores and AI estimates are never combined; INCONCLUSIVE is never shown as Low.
- Status and session log updated.
