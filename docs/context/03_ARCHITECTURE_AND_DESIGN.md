# 03: Architecture and Design (V1)

**Updated 2026-12-05 for decisions D-27 to D-46.** This file is the current design. Where it differs from SRDS v2, this file and the decision log win until the SRDS v2.1 update.

Detailed references:
- `docs/design/schema_v1.sql`: database (7 tables)
- `docs/design/api_contract_v1.md`: REST endpoints and payloads
- `docs/design/frontend_result_states.md`: check-in, processing and result UI states

Labels: **(SRDS)** = fixed by the SRDS · **(Decided)** = decision log · **(Proposed)** = implementation choice not yet confirmed.

## 1. V1 scope in one table
| Area | V1 decision |
|---|---|
| Language | English only: UI, prompts, text and voice answers, reports (D-29) |
| Check-in | 7 wellbeing prompts (frequency answer + optional text + voice in Voice mode), **not clinically scored** (D-31) |
| Validated questionnaires | PHQ-8 (depression), GAD-7 (anxiety), PC-PTSD-5 (PTSD); each skippable as a whole, processed independently, no score if partial (D-34, D-38) |
| Safety question | Separate, prominent, encouraged but **optional**; No / Yes / Prefer not to answer; unanswered or declined gives UNKNOWN (D-38, D-40) |
| Counselor notifications | In-app only; **only if sharing is on and the linked counselor is ACTIVE**; crisis on-screen guidance always shown (D-43) |
| ML predictions | Depression and PTSD only, from text (required) and voice (optional) (D-27, D-35) |
| Anxiety ML | None in V1; anxiety comes from GAD-7 only (D-27) |
| Display | Questionnaire scores and ML estimates in **separate sections, never combined** (D-34) |
| Processing | Asynchronous: FastAPI, Celery, Redis, Celery Beat, PostgreSQL (D-30, D-36) |
| Datasets | DAIC-WOZ only, after access is confirmed (Gate G1, D-28); EATD-Corpus excluded (D-33) |
| Future, not V1 | PCL-5 counselor-level assessment; multilingual; cross-lingual audio experiments |

## 2. Tech stack and runtime services
| Layer | Technology |
|---|---|
| Frontend (Mod-V) | React 18, Tailwind CSS, Recharts, MediaRecorder (WebM/Opus) (SRDS); Vite + TypeScript (Proposed, Q13) |
| API (Mod-IV) | Python 3.10+, FastAPI, Uvicorn, SQLAlchemy, Alembic, Passlib (Argon2id), PyJWT, ReportLab (SRDS) |
| Jobs | **Celery** workers, **Redis** broker, **Celery Beat** scheduler (Decided, D-36) |
| Database | **PostgreSQL 14+**: all persistent data, including task status (Decided) |
| Text (Mod-I) | Whisper (self-hosted, `language="en"`), DistilBERT or RoBERTa, crisis lexicon (SRDS + D-29) |
| Audio (Mod-II) | FFmpeg, librosa, webrtcvad, openSMILE eGeMAPS (SRDS) |
| Fusion (Mod-III) | scikit-learn logistic regression for Platt calibration (SRDS) |
| Explainability (Mod-VI) | shap (SRDS) |

**Docker Compose services:**
| Service | Role |
|---|---|
| `web` | Frontend |
| `api` | FastAPI |
| `worker` | Celery, queue `screening`, concurrency ≥ 5 (NFR), models loaded once per process |
| `beat` | Celery Beat |
| `redis` | Broker |
| `db` | PostgreSQL |
| volume `audio_store` | Encrypted audio files only; **never backed up** |
| volume `audio_keys` (tmpfs, RAM) | Per-file wrapped keys; shared by `api` and `worker`; **never on disk, never backed up**; lost on host restart by design (D-45) |
| `tmpfs` `/scratch` on `api` and `worker` | `TMPDIR`; the only place plaintext audio may exist, briefly (D-45) |
| read-only root filesystem on `api` and `worker` | Nothing can be written to persistent disk except the mounted volumes (D-45) |
| secret `audio_kek` | Key-encryption key; mounted only into `api` and `worker` |

All AI runs inside `worker`, with no external AI APIs.

## 3. Logical packages (SRDS Figure 5.1, unchanged)
```
Frontend & Visualization (Mod-V): WebUI, CheckInRecorder, ReportView, TrendCharts, CounselorPortal, AdminConsole
Backend, Database & Authentication (Mod-IV): AuthService, ConsentService, CheckInService, ScreeningOrchestrator,
                                              ReportService, CounselorService, AdminService | Database, AudioStore
Text Intelligence (Mod-I): SpeechToText, TextAnalyzer, CrisisDetector
Audio Intelligence (Mod-II): AudioPreprocessor, QualityChecker, AudioAnalyzer
Multimodal Fusion (Mod-III): FusionEngine, Calibrator, RiskClassifier
Explainability & Monitoring (Mod-VI): Explainer, TrendService
```
V1 additions inside existing packages (no new package):
- **QuestionnaireScorer** in Mod-IV Core Services (PHQ-8, GAD-7 and PC-PTSD-5 scoring, safety status; deterministic, no ML).
- **NotificationService** in Mod-IV Core Services (eligibility check, notification status changes; D-43).
- **AudioCrypto** in Mod-IV Data Storage (per-file keys, encryption, cryptographic erasure; D-42).
- **TextSufficiencyChecker** in Mod-I.
- `ScreeningOrchestrator` becomes the Celery task.

The physical deployment diagram stays out of the SRDS (D-08, D-22).

## 4. Repository layout (Proposed)
```
mindsense/
├── AGENTS.md, CLAUDE.md, docs/
├── frontend/src/{pages,components,api,hooks,state}/
├── backend/app/{main.py, core/(config,security,db), api/v1/, models/, schemas/,
│                services/(auth,consent,checkin,questionnaire_scorer,report,counselor,admin),
│                worker/(celery_app.py, tasks_screening.py, tasks_cleanup.py)}
├── backend/alembic/   backend/tests/
├── ml/{text,audio,fusion,explain}/  ml/{training,evaluation,notebooks}/  ml/artifacts/ (git-ignored)
└── docker-compose.yml  .env.example
```

## 5. Data model (Decided columns: see `docs/design/schema_v1.sql`)
The 7 tables are kept (D-18): `users`, `consents`, `questions`, `checkin_sessions`, `responses`, `screening_results`, `explanation_factors`.

Changes from the SRDS v2 ERD:
| Table | Change | Why |
|---|---|---|
| `questions` | + `instrument` (WELLBEING, PHQ8, GAD7, PCPTSD5, SAFETY), `item_code`, `answer_type` (FREQUENCY_5, FREQUENCY_4, YES_NO), `allows_text`, `allows_voice` | One item bank for prompts and instruments (D-31, D-34) |
| `responses` | + `answer_value`, `transcript_text` (separate from typed `answer_text`), `audio_duration_s`, `audio_deleted_at` (no key column; keys live only in the RAM keystore, D-45) | Typed vs transcript text (D-35); secure deletion (D-36) |
| `checkin_sessions` | + status `CANCELLED`, `task_id`, `attempts`, `error_code`, `submitted_at`, `processing_started_at`, `finished_at` | Task tracking and retention clock (D-36) |
| `screening_results` | Questionnaire columns per instrument: `*_status` (SCORED, SKIPPED, INCOMPLETE), `*_total`, `*_category`, `*_positive` (stored separately), plus `pcptsd5_trauma_exposure` and `pcptsd5_cutoff_used`; `safety_response` and `safety_status` (UNKNOWN when unanswered or declined); notification columns (`notification_status`, `notification_reason`, `notified_counselor_id`, timestamps); ML columns renamed `ml_depression_*` and `ml_ptsd_*` (level, confidence, prob, reason); `text_source`, `audio_used`, `model_version`, `crisis_language_flag`, `alert_reasons[]`. The old `anxiety_level` ML column is **removed**. | Separate storage (D-34, D-39); voluntary sections (D-38); notifications (D-43); no anxiety ML (D-27); reproducibility |
| `explanation_factors` | `condition` limited to DEPRESSION or PTSD; + `rank` | SHAP for ML only |

Class diagram impact (for SRDS v2.1):
- `Question` gains `instrument` and `answerType`;
- `ScreeningResult` gains the questionnaire and ML-prefixed attributes;
- `Response` gains `answerValue` and `transcriptText`;
- the relationships are unchanged.

## 6. Validated questionnaires and safety question (Decided, D-32, D-34, D-38 to D-41)
**General rules:**
- Implement the instruments **unmodified**, in English, with the exact published item wording, response options and attribution. Seed them from the official sources.
- Scoring is deterministic in `QuestionnaireScorer`. Never use ML for it.
- **Each questionnaire is processed independently** (D-38). Skipping or abandoning one never affects the others.
- Licensing: PHQ (including PHQ-8) and GAD-7 are public domain; no permission is needed to reproduce, display or distribute them. PC-PTSD-5 is public domain according to the VA and is used with attribution and documented limitations (D-41).

| Instrument | Items and options | Total | Categories (stored) | Positive screen (stored separately) |
|---|---|---|---|---|
| **PHQ-8** | 8 items, last 2 weeks, 0 to 3 (Not at all, Several days, More than half the days, Nearly every day) | 0 to 24 | 0 to 4 Minimal · 5 to 9 Mild · 10 to 14 Moderate · 15 to 19 Moderately severe · 20 to 24 Severe | **≥ 10** (D-39) |
| **GAD-7** | 7 items, last 2 weeks, 0 to 3 | 0 to 21 | 0 to 4 Minimal · 5 to 9 Mild · 10 to 14 Moderate · 15 to 21 Severe | **≥ 10** (D-32) |
| **PC-PTSD-5** | Trauma-exposure item; if Yes, 5 yes/no items, past month | 0 to 5 | none | **≥ `PCPTSD5_CUTOFF`** (configurable, default 4); the cut-off used is stored (D-41) |

**Completion status per instrument (D-38):**
- `SCORED`: every required item is answered. For PC-PTSD-5, this means exposure No, or exposure Yes plus all 5 items. Store the total, category and positive flag.
- `SKIPPED`: the participant chose "Skip this questionnaire", or never answered any item.
- `INCOMPLETE`: some items answered. **No score, no category, no positive flag.**

**Wording rules:**
- Categories are "screening ranges". A positive screen means "further evaluation is recommended". Neither is ever presented as a diagnosis (D-32, D-39).

**PC-PTSD-5 limitation text** (report, PDF, SRDS, thesis): research cut-offs were derived in other populations (the original validation was in a US veteran primary-care sample) and may not apply to MindSense's target users. Population-specific validation has not been done.

**PCL-5:** future counselor-level assessment only; not in V1.

### 6.4 Safety question (D-38, D-40)
- **Wording:** "Over the past few weeks, have you had thoughts that you would be better off dead, or thoughts of hurting yourself in some way?"
- **Options:** No (0) · Yes (1) · Prefer not to answer (2). Stored as `safety_response` = NO, YES, PREFER_NOT_TO_ANSWER or UNANSWERED.
- **`safety_status`:**
  - YES gives `YES_REPORTED`, which triggers the safety workflow (§8.2) and immediate support guidance;
  - NO gives `NO_REPORTED`;
  - PREFER_NOT_TO_ANSWER or UNANSWERED gives `UNKNOWN`.
- **Prominent and encouraged, never forced.** Submitting a check-in never requires it.
- `NO_REPORTED` is **never** displayed or treated as "safe" or "low risk". `UNKNOWN` is never treated as No.
- It is a proposed support mechanism, **not a validated suicide-risk assessment**. No feature, report or document may claim that it establishes a user's safety or risk level.

## 7. ML predictions: Depression and PTSD only (D-27, D-33, D-35)
### 7.1 Inputs
- **Typed text:** the optional wellbeing answers (`answer_text`).
- **Voice transcript:** Whisper `language="en"` on each voice answer (`transcript_text`). Only segments that pass the transcription-quality checks count as "usable"; the checks are set during validation.
- **Audio features:** 16 kHz mono, VAD, quality score Q (reject if Q < 0.45 or < 5 s of usable speech), eGeMAPS and spectral features. Q is a weighted geometric mean of SNR, speech ratio and clipping sub-scores (D-54; weights are placeholders until validation). Stored per recording as `responses.audio_quality`, `audio_speech_s`, `audio_valid`, `audio_features`.
- **Not used:** wellbeing frequency answers and questionnaire answers are **never** ML inputs (D-31, D-34).

### 7.2 Text sufficiency rule (D-35)
```
usable_text = typed text + usable transcript text (both, if present)
text_source = TYPED | TRANSCRIPT | BOTH | NONE
if words(usable_text) < NLP_MIN_WORDS:              # value set by validation (§7.3)
    ml_depression_level = ml_ptsd_level = INCONCLUSIVE
    reason = INSUFFICIENT_TEXT                      # never shown as Low
    (no audio-only prediction in V1)
else:
    p_t = TextModel(usable_text)                    # per condition
    if audio valid: p_a = AudioModel(features); p = w_t*p_t + w_a*p_a
    else:           p = p_t                         # text-only fallback
    p_c = Platt_condition(p)
    agreement = 1 - |p_t - p_a| (both) or 0.70 (text only);  conf_score = agreement * mean(signal quality)
    if conf_score < 0.45: level = INCONCLUSIVE, reason = LOW_CONFIDENCE
    elif p_c >= 0.65: HIGH   elif p_c >= 0.35: MODERATE   else: LOW
    confidence label = HIGH if conf_score >= 0.60 else LOW
    factors = top 3 SHAP features -> fixed plain-English phrases, tagged TEXT or AUDIO
```
- The fusion weights `w_t` and `w_a` and the Platt calibrators are fitted on DAIC-WOZ validation splits only.
- The 0.35, 0.65, 0.45 and 0.60 values come from SRDS v1 and must be **re-checked during validation**; report any change in the decision log.

### 7.3 Setting NLP_MIN_WORDS by validation (D-35)
1. On held-out DAIC-WOZ transcripts, truncate each sample to increasing lengths (for example 10, 20, 40, 80, 160 words, and full length).
2. For each length, measure Macro-F1, ROC-AUC and expected calibration error for each condition.
3. Choose the smallest length at which performance and calibration are within a pre-registered tolerance of full-length performance. The team agrees the tolerance before running the experiment.
4. Store the value and the evidence in `ml/evaluation/text_sufficiency.md` and log a decision entry.
5. Until then, development uses a placeholder value. ML outputs must not be reported or shown to real participants.

### 7.4 Validation claims (scientific validity)
- Report metrics only on DAIC-WOZ English data. Never claim clinical validation for the MindSense population.
- Never use EATD-Corpus to support any validation claim (D-33).
- Save `model_version` with every result.

## 8. Screening workflow (D-30, D-36)
### 8.1 End-to-end flow
**1. Answering (synchronous, fast):**
- Answers are saved item by item.
- Audio upload is validated immediately: type, 5 to 120 s, 10 MB or less.
- Text is checked against the crisis lexicon on save.
- If `SAFETY_1 = Yes` or the lexicon matches, the API returns `crisis: true` and the UI shows the crisis panel at once.

**2. Submit (synchronous, under 1 s):** require consent and the 7 wellbeing frequency answers only (questionnaires and the safety question are optional, D-38); return `warnings` for an unanswered safety question or unfinished questionnaires; set `SUBMITTED` and `submitted_at`; **enqueue after the commit**; store `task_id`; return **202**.

**3. Celery task `screening.screen_session(session_id)`.** Settings: `acks_late=True`, `task_reject_on_worker_lost=True`, `worker_prefetch_multiplier=1`, `autoretry_for=(TransientError,)`, `retry_backoff=True`, `max_retries=3`, `soft_time_limit=240 s`, `time_limit=300 s`. Steps:
- a. **Idempotency guard:** `SELECT ... FOR UPDATE` on the session. If it is `COMPLETED`, return. If it is not `SUBMITTED` or `PROCESSING`, return. Otherwise set `PROCESSING`, `attempts += 1` and `processing_started_at`.
- b. Score each questionnaire independently (status, total, category, positive flag) and derive `safety_status` (§6).
- c. Mod-I: transcribe voice answers, run the crisis lexicon on all text, apply the sufficiency rule, run the text models.
- d. Mod-II: audio features and audio models (Voice mode, valid audio, sufficient text).
- e. Mod-III: fusion, calibration, levels, confidence.
- f. Mod-VI: SHAP top 3 factors.
- g. Alert reasons and the counselor notification decision (§8.2).
- h. **One transaction:** insert into `screening_results` (unique `session_id`; `ON CONFLICT DO NOTHING`), including the notification fields, and into `explanation_factors`; set `COMPLETED` and `finished_at`. A retried job can never create a second notification, because the unique `session_id` prevents a second row.

**4. Failure handling:**
- Transient errors are retried up to 3 times.
- After that, or after a permanent error, the session becomes `FAILED` with an `error_code` (MODEL_ERROR, STORAGE_ERROR, TIMEOUT), and no partial result is saved.
- The participant can retry; the retry is idempotent.
- **Insufficient text is not a failure**: the session completes with ML INCONCLUSIVE and the questionnaire scores.

**5. Status tracking:** the source of truth is PostgreSQL (`status`, `task_id`, `attempts`, `error_code`, timestamps). The Redis result backend is not used for status (`task_ignore_result=True`).

**6. Client:** polls `GET /checkins/{id}/status` (see `frontend_result_states.md`).

### 8.2 Alert reasons, crisis guidance and counselor notifications (D-43)
**Alert reasons** are computed for every result and are always shown to the participant:

| Code | Condition | Type |
|---|---|---|
| `SAFETY_QUESTION_YES` | Safety response is Yes | Crisis |
| `CRISIS_LANGUAGE` | Crisis lexicon matched in typed text or transcript | Crisis |
| `PHQ8_POSITIVE` | PHQ-8 SCORED and ≥ 10 | Review |
| `GAD7_POSITIVE` | GAD-7 SCORED and ≥ 10 | Review |
| `PCPTSD5_POSITIVE` | PC-PTSD-5 SCORED and ≥ cut-off | Review |
| `ML_HIGH_DEPRESSION`, `ML_HIGH_PTSD` | AI estimate HIGH | Review |

**1. On-screen crisis guidance: always, with no consent condition.**
- When the safety answer is Yes or crisis words are saved, the API returns `crisis: true` immediately and the UI shows the crisis panel.
- The report repeats it.
- This works the same whether sharing is on or off.

**2. Counselor notification: only with consent** (`NotificationService.decide`):
```
if alert_reasons is empty:                         notification_status = NOT_REQUIRED
elif not consent.sharing_enabled:                  NOT_SENT, reason = SHARING_OFF
elif consent.counselor_id is NULL:                 NOT_SENT, reason = NO_COUNSELOR_LINKED
elif counselor.status != ACTIVE:                   NOT_SENT, reason = COUNSELOR_UNAVAILABLE
else:                                              AWAITING_COUNSELOR, notified_counselor_id = counselor,
                                                   notification_created_at = now(), alert_status = PENDING
```
- This applies equally to crisis and review reasons. **There is no path that skips the `sharing_enabled` check.**
- When nothing is sent, `alert_status = NONE`.

**3. Status changes after creation:**
| Status | Change |
|---|---|
| AWAITING_COUNSELOR | Becomes SEEN when the counselor's notifications endpoint returns the item; sets `notification_seen_at`. |
| SEEN or AWAITING_COUNSELOR | Becomes REVIEWED when the counselor marks the alert reviewed (`alert_status` also becomes REVIEWED). |
| AWAITING_COUNSELOR | Becomes WITHDRAWN when the participant turns sharing off or unlinks or changes the counselor. |
| SEEN | **Cannot be recalled.** It keeps status SEEN and gets `notification_access_revoked_at` (D-44). |
| (all) | The counselor loses access to that participant at once when sharing is off. Turning sharing on again **never resends or recreates** notifications; they are created only once, by the screening job (D-44). |
| AWAITING_COUNSELOR | Becomes UNDELIVERABLE (reason COUNSELOR_UNAVAILABLE) when the admin deactivates the counselor, or their account is no longer ACTIVE. |

**4. Escalation policy disclosure (fixed text, see the API contract §2; wording rules in D-46):**
- MindSense is not monitored in real time and is not an emergency service.
- A linked counselor gets in-app notifications only when sharing is on, and may not see them right away.
- The text is shown at consent, in Privacy Settings and in the crisis panel.
- The participant always sees the actual notification status for each result. The UI never implies that anyone is watching, or that a counselor or emergency team has responded. The banned phrases are listed in D-46.

**5. Delivery channel:** in-app only in V1 (no email or SMS).

### 8.3 Audio retention and cryptographic erasure (Celery Beat, hourly; D-10, D-36, D-42)
**Retention policy:** raw audio is erased at the earliest of:
- 24 h after the session's `finished_at` (COMPLETED or FAILED);
- immediately on CANCELLED, on re-record (old clip), or on account deletion;
- 24 h after upload for sessions never submitted.

**Per-file encryption (envelope encryption, D-42 and D-45):**
- On upload, the API creates a random **256-bit data key for that one file**.
- The audio is encrypted with AES-256-GCM **while it streams in**, and the ciphertext is written to `audio_store`.
- The data key is wrapped by the KEK and stored **only in the RAM keystore** (`audio_keys` tmpfs volume, one entry per response ID).
- **No key material is ever written to PostgreSQL, Redis, logs, persistent disk or backups.**
- The KEK lives only in a Docker or host secret, readable only by `api` and `worker`.

**Why erasure is permanent (verification of D-42):**
- The only copy of a data key is in RAM. Deleting that keystore entry destroys the key.
- After that, the encrypted file, any leftover copy of it, and any remnant on the SSD are permanently unreadable.
- Backups cannot help: `audio_store` and `audio_keys` are never backed up, and PostgreSQL holds no keys or audio.
- If the server restarts, every key in RAM is gone. Unprocessed voice sessions become `FAILED` (`AUDIO_KEY_LOST`) and the participant re-records.

**No plaintext left behind (verification of D-45):**
- `api` and `worker` run with a **read-only root filesystem**. The only writable places are `/scratch` (tmpfs, `TMPDIR`), `audio_store` (ciphertext only) and `audio_keys` (tmpfs).
- Upload spooling and every Python `tempfile` therefore use RAM.
- The worker decrypts into `/scratch` only. FFmpeg, VAD and feature extraction read and write `/scratch` paths, which are deleted in `finally` blocks.
- Core dumps are disabled (`ulimits: core: 0`).
- Celery and Redis messages carry IDs only. Logs never contain audio, transcripts or answers.
- Production host requirement: swap disabled or encrypted.

**Cryptographic erasure** (task `cleanup.delete_expired_audio`, hourly, idempotent). For each clip that matches the policy:
1. **Destroy the key** (delete its keystore entry). The audio is now unrecoverable.
2. Delete the encrypted file.
3. Set `audio_path = NULL` and `audio_deleted_at = now()`.
4. Log only IDs and counts.

If the file delete fails, the key is already gone, so the leftover ciphertext is unreadable; the next run retries the delete. A daily check reports orphaned files and orphaned keys.

**Verification tests (Phase 3, required):**
- after erasure, decrypting the file fails because no key is found;
- no file under `/scratch` remains after processing (success, failure and timeout paths);
- a `pg_dump` contains no key material;
- the containers really are read-only (writing to `/app` or `/tmp` fails);
- a simulated restart loses keys and marks pending voice sessions `AUDIO_KEY_LOST`.

**What is kept:** transcripts and audio features are part of the participant's record under consent and are deleted with the account.

## 9. Session state machine
| From | Trigger | To |
|---|---|---|
| (start) | Participant starts a check-in (consent required) | IN_PROGRESS |
| IN_PROGRESS | Submit passes validation | SUBMITTED (job enqueued) |
| IN_PROGRESS | Cancel | CANCELLED (audio deleted at once) |
| SUBMITTED | Worker starts | PROCESSING |
| PROCESSING | Result saved | COMPLETED |
| PROCESSING | Retries exhausted or permanent error | FAILED |
| FAILED | Participant retries | SUBMITTED |

## 10. API summary
See `docs/design/api_contract_v1.md`. Key contracts:
- `PATCH /checkins/{id}/submit` returns `202`.
- `GET /checkins/{id}/status` is used for polling.
- `GET /results/{id}` returns the separate `questionnaires` and `ml` blocks, plus `safety` and `alert`. There is never a combined score.
- Admin routes never expose screening data. Counselor routes check sharing on every call.
- `GET /counselor/notifications` lists consent-gated notifications and marks them SEEN. The result includes a `counselorNotification` block so the participant sees exactly what was sent.

## 11. Privacy and safety checklist (applies to every feature)
- Disclaimer on every result surface (screen and PDF).
- Questionnaire scores and ML estimates are kept separate. INCONCLUSIVE, SKIPPED, INCOMPLETE and UNKNOWN are never shown as Low or Safe.
- The safety question is voluntary. It is never claimed to assess risk, and "No" is never shown as safe.
- Server-side role, ownership and sharing checks on every request, including notifications. Admins are blocked from screening data.
- Counselor notifications only when sharing is on and the counselor is ACTIVE. Crisis guidance is always shown on screen. The escalation policy is disclosed. Nobody is presented as monitoring the system.
- Audio uses per-file keys held only in RAM and is erased cryptographically within 24 h. No plaintext on persistent disk, and no keys or audio in backups, logs or queue messages (D-45).
- Withdrawn notifications stay withdrawn. Seen ones are not recalled, but access ends. Re-enabling sharing never resends (D-44).
- Crisis texts follow D-46: helplines first, "not monitored in real time", and no implied response.
- PC-PTSD-5 cut-off is configurable, and its limitation is stated wherever it is shown.
- English only; no external AI services.
