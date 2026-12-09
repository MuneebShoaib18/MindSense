# 04: Decision Log

Format: **ID · Date · Decision**, then the reason, the alternatives considered and the impact. Newest entries at the bottom.
Add a new entry for every decision. Do not edit old entries; supersede them with a new one ("Supersedes D-xx").

---

## Phase 0: Proposal and SRDS v1.0 (approved proposal; SRDS v1.0 dated 2026-11-25)

**D-01 · ≤ 2026-11-25 · Screen three conditions: Depression, Anxiety, PTSD**
- Reason: these are common conditions with validated reference scales (PHQ-9, GAD-7, PCL-5), and public speech and text research exists for them.
- Impact: three outputs per check-in; three calibrators; per-condition factors.

**D-02 · ≤ 2026-11-25 · Multimodal input (voice and text), with typing as a fallback**
- Reason: voice carries signals that words miss, and the literature shows fusion beats a single input. Typing keeps the system usable without a microphone, in noisy rooms or when a person cannot speak aloud.
- Alternative: text-only questionnaire (rejected: no voice signal); voice-only (rejected: excludes users and fails on bad audio).

**D-03 · ≤ 2026-11-25 · Six-module decomposition (Mod-I to Mod-VI) with fixed owners**
- Reason: clear division of work between two members, matching the approved proposal. See the ownership table in 01.

**D-04 · ≤ 2026-11-25 · Non-diagnostic positioning, adults (18+) only**
- Reason: ethical and legal safety. The system supports, and does not replace, clinical judgment.
- Impact: notices on every screen and PDF; age confirmation at registration.

**D-05 · ≤ 2026-11-25 · Self-hosted open models (Whisper, DistilBERT or RoBERTa, openSMILE); no paid cloud AI**
- Reason: privacy of mental health data, no recurring cost, and an offline-capable demo.

**D-06 · ≤ 2026-11-25 · Calibrated fusion with an Inconclusive level and a text-only fallback; SHAP explanations**
- Reason: weak or contradictory signals should not be shown as Low risk. Explanations build trust and meet the explainability objective.
- Thresholds: see 03 §8 (0.35 / 0.65 risk cut-offs, 0.45 confidence floor, 0.60 high-confidence, 0.15 notable change).

**D-07 · ≤ 2026-11-25 · Raw audio deleted within 24 h; counselor access only by opt-in sharing**
- Reason: data minimization for sensitive biometric data, and participant control.

## Revision 1 (2026-12-04): SRDS rewrite after review feedback

**D-08 · 2026-12-04 · Removed: revision history, Document Conventions page, physical deployment architecture**
- Reason: reviewer or supervisor feedback asked for a shorter, simpler document.
- Impact: the SRDS has no deployment diagram. The deployment plan lives only in these notes (Docker Compose, see 03 §1).

**D-09 · 2026-12-04 · Formatting rules for documents**
- Decision: Heading 1 at 14 pt and Heading 2 at 12 pt; justified text; non-bold List of Figures; no em dashes; simple wording.
- Reason: explicit request from the project owner.

**D-10 · 2026-12-04 · Role renamed: "Student" → "Participant" everywhere**
- Reason: the project owner asked to remove the word "Student". The system serves any adult, not only university students.
- Alternatives: "User" (too generic; collides with the User/Account base class), "Client" (collides with the browser client). "Participant" was chosen.

**D-11 · 2026-12-04 · Term "Professional" replaced by "Counselor" everywhere**
- Reason: explicit request; one clear name for the reviewing role.

**D-12 · 2026-12-04 · Product Scope reduced to "users and their tasks"; the in-scope/out-of-scope table was removed**
- Reason: explicit request.

**D-13 · 2026-12-04 · Functional requirements rewritten from the user's perspective**
- Decision: removed the system-internal FR sections (Virtual Check-in Capture Mod-V/IV, Text Intelligence Pipeline Mod-I, Audio Intelligence Pipeline Mod-II) and rewrote all FRs as "The participant/counselor/admin shall be able to ...".
- Reason: explicit request; FRs should describe user-visible behaviour. Pipeline internals belong in the design chapter.

**D-14 · 2026-12-04 · Use case diagram: no UC-IDs in the diagram; renamed two use cases**
- Renames: "Review Consented Cases & Flagged Alerts" → "Review Consented Cases"; "Track Longitudinal Progress & History" → "Track Longitudinal Progress".
- Reason: explicit request. The IDs remain in the use case tables and headings.

**D-15 · 2026-12-04 · NFR rows removed: "Raw Audio Hygiene" and "Usability & Calibration"**
- Reason: explicit request. Note that the 24 h audio deletion remains as a security requirement (SFR-010).

**D-16 · 2026-12-04 · Safety and Security section rewritten in simple wording**
- Reason: explicit request.

**D-17 · 2026-12-04 · Class diagram redone from the user perspective**
- Decision: User/Account abstract class with Participant, Counselor and Admin; domain classes only (AI engine classes removed).
- Reason: the reviewer said the old diagram was wrong, including its arrow types.

**D-18 · 2026-12-04 · ERD: removed the CounselorLink and CounselorNote tables (9 → 7 tables)**
- Decision: the counselor link and sharing flag moved into `consents` (`counselor_id`, `sharing_enabled`). The note moved into `screening_results` (`counselor_note`, `reviewed_by`).
- Reason: explicit request for a "proper ERD". It also gives a simpler schema, with one consent row per participant.
- Trade-offs:
  - a participant can link **only one counselor at a time**;
  - only **one note per result**, with no note history;
  - no `reviewed_at` timestamp. Revisit if needed (see Q9).

## Revision 2 (2026-12-05): SRDS reformatted to match the "Craftra AI" reference SRDS

**D-19 · 2026-12-05 · Adopted the Craftra AI SRDS format**
- What changed:
  - cover style; order Contents → List of Figures → List of Tables;
  - FR tables with columns Req. ID | Requirement | Description | Use Case; IDs `SFR-001..026`;
  - an Actors section and a Use Case Summary table;
  - one page per use case, with its own diagram and a fully dressed table;
  - UI section with one paragraph plus one figure per screen;
  - draw.io-style framed black-and-white diagrams;
  - a system sequence diagram plus one per use case, with alt/opt/loop frames;
  - a navigation state machine; a swimlane activity diagram; pseudocode.
- Reason: the project owner asked for the structure, format and diagram style of Craftra AI, another team's SRDS, used as a template. Content was **not** copied.

**D-20 · 2026-12-05 · Added the internal "System" actor and two system use cases**
- Use cases added: UC-10 Run Multimodal Screening and UC-11 Delete Expired Audio. The total is now 11 use cases.
- Reason: the Craftra format models background work as a System actor; both behaviours already existed as requirements.

**D-21 · 2026-12-05 · Class diagram uses composition diamonds (following Craftra)**
- Reason: format alignment. **Pending confirmation**, because the reviewer had criticized arrows in the earlier diagram (see Q8).

**D-22 · 2026-12-05 · Deployment diagram kept out, even though Craftra has one**
- Reason: D-08 (an explicit removal request) takes priority over format matching.

**D-23 · 2026-12-05 · Detailed tables dropped from the SRDS; their logic moved to text and pseudocode**
- Tables dropped:
  - module ownership table;
  - existing-systems comparison table;
  - error-handling table;
  - database entity and enum tables;
  - state transition table;
  - fusion decision table;
  - the four algorithm boxes.
- Reason: Craftra has no equivalents. **These details are preserved in this memory pack** (01, 03).

**D-24 · 2026-12-05 · Performance target wording changed**
- Change: v1 said "server response ≤ 500 ms per call". v2 says "page loads and ordinary actions ≤ 2 s".
- Reason: matches the Craftra style (user-perceived time).
- Implementation guidance: still aim for API p95 ≤ 500 ms.

**D-25 · 2026-12-05 · Five more UI screens designed**
- Screens: Login, Sign Up, Participant Dashboard, Consent & Privacy Settings, Admin User Management. These join the existing Voice Check-in, Result, History and Counselor Dashboard screens.
- Reason: Craftra documents every main screen. The mock-ups are in `docs/ui-mockups/`.

**D-26 · 2026-12-05 · Project memory pack created** (this folder)
- Reason: development will continue with other AI tools, which need full context.

## Pre-development decisions (2026-12-05): set by the project owner

**D-27 · 2026-12-05 · Anxiety is scored with the GAD-7 questionnaire in V1; no anxiety ML model** *(Supersedes the anxiety part of D-01 and D-06; resolves Q1)*
- Decision: do not train a separate anxiety prediction model in V1. Calculate the anxiety screening score from the validated **GAD-7**:
  - 7 items, each scored 0 to 3 ("Not at all", "Several days", "More than half the days", "Nearly every day") over the last 2 weeks;
  - total score from 0 to 21.
- Reason:
  - no suitable labelled anxiety speech or text dataset exists (DAIC-WOZ labels depression and PTSD; EATD-Corpus labels depression only);
  - a validated questionnaire is more reliable and defensible than an unvalidated model.
- Licensing: the GAD-7 (and PHQ) were developed with an educational grant from Pfizer and are in the public domain. No permission is needed to reproduce, translate, display or distribute them. Use the item wording unmodified and credit the authors.
- Impact:
  - Mod-I, Mod-II and Mod-III models cover **Depression and PTSD only**;
  - the anxiety result has no fusion, calibration or SHAP steps; its "reasons" are the highest-scoring GAD-7 items;
  - the score-to-level mapping is still to confirm (see Q17);
  - the SRDS needs updating (SFR-016 to SFR-018, UC-10 includes, Mod-III text).

**D-28 · 2026-12-05 · Dataset access must be confirmed before any model training** *(Updates Q3)*
- Decision: the team must submit the required dataset application(s), for example the DAIC-WOZ agreement, and verify that the data has been received and is usable **before** model training starts.
- Reason: training plans are meaningless without confirmed data, and licence terms may restrict use.
- Impact: Gate **G1** is added before Phases 4 to 6. Platform phases (1 to 3) can proceed in parallel.

**D-29 · 2026-12-05 · English only; no multilingual support in the FYP scope** *(Resolves Q2)*
- Decision: the user interface, check-in questions, typed responses, voice responses and screening reports are all in **English**. Urdu, Roman Urdu and any multilingual support are **out of scope**.
- Reason (previous team decision, now recorded): Urdu or Roman Urdu would need extra NLP processing, there are few datasets, and it would add model validation work.
- Impact:
  - Whisper runs with `language="en"`, and English-only variants such as `base.en` or `small.en` may be used;
  - the crisis lexicon and the explanation phrases are English;
  - EATD-Corpus (Mandarin) no longer fits the text pipeline (see Q15).

**D-30 · 2026-12-05 · Screening is processed asynchronously, never in one long HTTP request** *(Resolves the principle of Q4; the library choice is still open)*
- Decision: the submit endpoint does fast validation only, then returns **202 Accepted** with the session ID. A separate background worker then runs the pipeline:
  1. validate the text and audio;
  2. process the text with the NLP model;
  3. extract audio features;
  4. run the ML models;
  5. combine the results;
  6. generate the report;
  7. save to the database.
  The client polls a status endpoint until the session is COMPLETED or FAILED.
- Reason: STT, feature extraction and inference can take up to 60 s on CPU. A blocking request would time out, freeze the UI and waste server threads.
- Impact: a job queue and worker process are needed, along with job status, retries and timeouts (see 03 §10). The library is still to be chosen (Q4).

**D-31 · 2026-12-05 · Check-in design: 7 wellbeing prompts with frequency answers, optional text, and voice** *(Resolves Q6; changes the answer format in SFR-012 and SFR-013)*
- The 7 prompts (version 1, English):
  1. How have you been feeling emotionally over the past few days?
  2. How often have you felt sad, low, or hopeless recently?
  3. How often have you felt nervous, anxious, or overwhelmed?
  4. Have you experienced difficulty falling asleep or staying asleep?
  5. Have you lost interest in activities you normally enjoy?
  6. Have you experienced unwanted or distressing memories of difficult experiences?
  7. How much have your emotions affected your daily activities?
- Answer format:
  - a frequency answer (Never, Rarely, Sometimes, Often, Almost Always);
  - an **optional** open-ended typed response;
  - a voice response for the conversational check-in.
- **Rule:** these are proposed wellbeing prompts, **not validated clinical instruments**. They must **not** be used to generate clinical scores. Validated scoring comes only from separately implemented, authorized instruments: GAD-7 (adopted in D-27), and PHQ-8 or a PTSD screen only if added later (Q16).
- Impact:
  - the `questions` and `responses` tables need answer-type and answer-value fields (proposed schema in 03 §5.1);
  - typed text is now optional, so the 15-word minimum in SFR-013 applies only when text is given;
  - Text-mode sessions with too little text give Inconclusive for Depression and PTSD (Q18);
  - the SRDS needs updating.

## Finalized V1 decisions (2026-12-05, evening): set by the project owner
These supersede the "Proposed" or "suggested default" items they resolve. The design docs (03 and `docs/design/`) were rewritten to match on the same day (D-37).

**D-32 · 2026-12-05 · GAD-7 categories** *(Resolves Q17; supersedes the Low/Moderate/High mapping proposed under D-27)*
- Use the standard four severity categories: 0 to 4 Minimal, 5 to 9 Mild, 10 to 14 Moderate, 15 to 21 Severe.
- A score of **10 or above is a positive screen for further evaluation**.
- The categories are **never described as clinical diagnoses**.
- The GAD-7 is not mapped to the ML Low/Moderate/High scale.

**D-33 · 2026-12-05 · EATD-Corpus excluded from V1** *(Resolves Q15)*
- EATD-Corpus is excluded from V1 model training **and** validation, because it is Mandarin and V1 is English only (D-29).
- It may stay as a future research reference for cross-lingual acoustic feature experiments.
- It **must not** be used to claim that the English audio model is validated. V1 training and validation use DAIC-WOZ only, after Gate G1 (D-28).

**D-34 · 2026-12-05 · Validated questionnaires alongside the ML results** *(Resolves Q16; extends D-27 and D-31)*
- **Depression:** PHQ-8, total 0 to 24. Categories: 0 to 4 Minimal, 5 to 9 Mild, 10 to 14 Moderate, 15 to 19 Moderately severe, 20 to 24 Severe.
- **Anxiety:** GAD-7, total 0 to 21. Categories as in D-32.
- **PTSD:** PC-PTSD-5, total 0 to 5, from five yes/no questions. It starts with a trauma-exposure question; with no exposure, the score is 0. A score of **4** is an **initial reference threshold, subject to population-specific validation**.
- **PCL-5** is kept only as a possible **future counselor-level** assessment; it is not mandatory in V1.
- Questionnaire scores are **displayed separately** from ML predictions and are **never combined or averaged** into one score.
- The PHQ-8 has **no suicidal-ideation item**, so V1 keeps a **separate direct safety question** together with the existing crisis escalation (crisis lexicon, helplines, alert).
- Reason: validated instruments give scientifically defensible scores. The ML outputs are preliminary research estimates and must not be blended with them.

**D-35 · 2026-12-05 · Insufficient text handling for the ML predictions** *(Resolves Q18; supersedes the fixed 10-word and 15-word minimums from v1 and D-31)*
- The Depression and PTSD ML predictions are **INCONCLUSIVE whenever the text input is insufficient**:
  - if the typed text is insufficient and there is no usable voice transcript, the result is INCONCLUSIVE;
  - if there is no typed text but the voice transcript has enough usable text, the NLP models may run;
  - if neither source has enough text, both NLP predictions are INCONCLUSIVE.
- INCONCLUSIVE is **never** interpreted or displayed as Low.
- Anxiety (GAD-7) stays available whenever the GAD-7 is completed, whatever the text situation.
- The minimum text requirement is **set through model validation**, not chosen arbitrarily (procedure in 03 §7.3).
- Interpretation recorded for implementation: in V1 the fused ML prediction needs sufficient text. Audio features are fused only when the text is sufficient; no audio-only prediction is produced.

**D-36 · 2026-12-05 · Background processing: Celery with Redis** *(Resolves Q4; implements D-30)*
- Roles: FastAPI for the backend APIs; Celery for asynchronous screening jobs; Redis as the message broker; Celery Beat for the hourly audio cleanup; PostgreSQL as the persistent application database.
- Required: retry handling, task status tracking and idempotent screening jobs.
- The hourly cleanup securely deletes expired raw audio according to the retention policy (03 §8.3).

**D-37 · 2026-12-05 · Design documents updated to match D-32 to D-36**
- Updated: architecture, database schema (`docs/design/schema_v1.sql`), API contracts (`docs/design/api_contract_v1.md`), screening workflow, and frontend result states (`docs/design/frontend_result_states.md`).
- The V1 scope is unchanged otherwise: no new languages, no new datasets and no extra features.
- Small implementation choices made while writing the design are marked **(Proposed)** and listed in 06 as Q20 to Q24.

## Confirmation of Q20 to Q24 (2026-12-05, night): set by the project owner

**D-38 · 2026-12-05 · Questionnaire completion and the safety question are voluntary** *(Resolves Q20, with an adjustment)*
- A participant may **skip an entire questionnaire**. A **partially completed** questionnaire produces **no score** (status INCOMPLETE).
- **Each completed questionnaire is processed independently** of the others.
- The direct safety question is **prominent and strongly encouraged, but not required**. Participants are not forced to disclose sensitive information to use the platform.
- If the safety question is unanswered or declined, the safety status is **UNKNOWN**. It is **never** recorded or shown as Safe or Low.
- Supersedes: "the safety question is required" (D-34, API contract v1 earlier draft).

**D-39 · 2026-12-05 · PHQ-8 positive screen at 10 or above** *(Resolves Q21)*
- PHQ-8 total of 10 or more is a positive screen.
- **Severity category and positive-screen status are stored separately.** The same is done for GAD-7 (cut-off 10) and PC-PTSD-5 (configurable cut-off).
- A positive screen is **never presented as a diagnosis**.

**D-40 · 2026-12-05 · Safety question wording and response options** *(Resolves Q22; supersedes the wording proposed in 03 §6.4)*
- Wording: "Over the past few weeks, have you had thoughts that you would be better off dead, or thoughts of hurting yourself in some way?"
- Options: No · Yes · Prefer not to answer.
- **Yes** triggers the safety workflow and immediate support guidance. **Unanswered or Prefer not to answer** is recorded as **UNKNOWN**.
- This is a **proposed safety mechanism, not a validated suicide-risk assessment**. MindSense must never claim that it establishes a user's safety or risk level. An answer of "No" is not shown as "safe" or "no risk".

**D-41 · 2026-12-05 · PC-PTSD-5 adopted with attribution and limitations** *(Resolves the first part of Q23)*
- The PC-PTSD-5 is public domain according to the VA. It is used in the academic prototype with proper attribution and documented limitations.
- Its original administration and scoring are kept:
  1. the trauma-exposure question;
  2. if No, the screen is complete with score 0;
  3. if Yes, the five symptom questions follow.
- The **cut-off is configurable** (`PCPTSD5_CUTOFF`, default 4 per D-34), and the cut-off used is stored with every result.
- Limitation: research cut-offs come from other populations (originally a US veteran primary-care sample) and may not transfer to MindSense users. This must be stated in the report, the SRDS and the final thesis.

**D-42 · 2026-12-05 · Per-file encryption and cryptographic erasure for audio** *(Resolves the second part of Q23)*
- Each audio file has its **own securely managed encryption key**.
- After the retention period: **destroy the key**, then delete the encrypted file.
- Make sure **temporary files and backups never keep accessible raw audio**. The implementation rules are in 03 §8.3.

**D-43 · 2026-12-05 · Counselor notifications with strict consent restrictions** *(Resolves Q24)*
- **Who triggers a notification:** positive PHQ-8, GAD-7 or PC-PTSD-5 screens, High AI results, and crisis responses.
- **When it is sent:** **only** when the participant has explicitly turned sharing on **and** has a linked counselor who is ACTIVE. The `sharing_enabled` authorization rule is **never bypassed**, including for crisis responses.
- **Crisis responses always** trigger immediate **on-screen safety guidance**, whatever the sharing setting.
- **Escalation policy:** any automatic crisis notification follows a **clearly disclosed escalation policy**. The UI must never imply that someone is monitoring the system when nobody is.
- **Delivery tracking:** delivery status is recorded for every result. Unavailable counselors (no counselor linked, PENDING or DEACTIVATED, sharing off or withdrawn) are handled explicitly and shown to the participant.
- Delivery channel in V1: **in-app only** (the counselor dashboard). Email or SMS would be new features and are out of V1 scope.

## Pre-Phase-1 verification (2026-12-05, late night): requested by the project owner
The project owner approved in-app-only notifications (no email or SMS in V1) and asked for three checks before Phase 1. Each check found something to tighten; the fixes are recorded here.

**D-44 · 2026-12-05 · Notification withdrawal and no resending** *(Refines D-43)*
- **Sharing turned off, or counselor unlinked:**
  - notifications still `AWAITING_COUNSELOR` (not yet seen) become `WITHDRAWN` and disappear from the counselor's dashboard;
  - notifications already `SEEN` **cannot be recalled** (the counselor has already seen them). They keep the status `SEEN` as an honest record, and a new field `notification_access_revoked_at` marks when access ended.
  - The counselor loses access to all of that participant's data at once (HTTP 403), whatever the notification status.
- **Turning sharing back on never resends or recreates old notifications:**
  - notifications are created **only once**, by the screening job, when a result is first saved;
  - nothing ever re-evaluates old results for notification;
  - `WITHDRAWN` is final.
  - Re-enabling sharing restores read access to the participant's results (existing D-07 consent model) but produces **no notifications** for them.
- **A newly linked counselor** never receives notifications created for a previous counselor.
- Participant text for a seen-then-revoked notification: "Your counselor saw this notification before you turned sharing off. They can no longer open your results."
- Reason: honest records, and no surprise disclosures after a participant re-enables sharing.

**D-45 · 2026-12-05 · Audio keys are never persisted or backed up (RAM keystore)** *(Refines D-42; supersedes the `responses.audio_key_wrapped` column)*
- Problem found:
  - D-42 stored each file's wrapped key in PostgreSQL;
  - database **backups would keep copies of those wrapped keys**;
  - so a backup plus a leftover encrypted file plus the master key could recover audio after "erasure".
- Fix:
  - each recording's data key (AES-256-GCM, 256-bit, one per file) is wrapped by the key-encryption key (KEK) and stored **only in a RAM-backed keystore** (a tmpfs volume shared by `api` and `worker`);
  - **no key material is stored in PostgreSQL, Redis, logs or any backup**;
  - destroying a key means deleting its keystore entry; after that, the encrypted file and any leftover copy of it are **permanently unreadable**.
- Temporary files:
  - `api` and `worker` run with a **read-only root filesystem**, with `TMPDIR` pointing to a RAM tmpfs (`/scratch`);
  - uploads are encrypted while they stream in;
  - decryption and FFmpeg/VAD/feature work happen only in `/scratch` and are deleted in `finally` blocks;
  - core dumps are disabled.
  - The production host should have swap disabled or encrypted, so RAM pages holding audio or keys are never written to disk unencrypted.
- Backups: the `audio_store` and `audio_keys` volumes are **never backed up**. PostgreSQL backups contain no keys and no audio.
- Trade-off (accepted by design): if the server restarts, the RAM keystore is lost.
  - Completed sessions lose nothing, because their audio is meant to be erased anyway.
  - Sessions still waiting for processing become `FAILED` with `error_code = AUDIO_KEY_LOST`, and the participant re-records the voice answers. The typed answers and questionnaire answers are kept.
- Schema change: remove `responses.audio_key_wrapped`. The keystore entry is addressed by the response ID.

**D-46 · 2026-12-05 · Emergency guidance wording: no implied monitoring or response** *(Refines D-43)*
- Every crisis panel, report and PDF states: **"MindSense is not monitored in real time. No counselor or emergency team is automatically alerted to respond. If you are in danger, call 1122 now."**
- Notification lines describe **only the technical fact** (an item was placed on the counselor's MindSense dashboard) and always add that it is not an emergency alert and may not be seen for some time.
- Helplines are always shown **above** any notification line.
- **Banned phrases** anywhere in the UI, PDF or docs:
  - "help is on the way"
  - "we have alerted" / "we've alerted"
  - "someone will contact you" / "your counselor will contact you"
  - "you are being monitored"
  - "a counselor is reviewing this now"
  - "you are safe"
- The `REVIEWED` status text is "Your counselor marked this result as reviewed in MindSense." It is a record, not a promise of contact.
- Counselor screens show: "Participants are told MindSense is not monitored in real time. Follow your institution's own procedures for urgent concerns."

## Phase 1: Implementation (started 2026-12-05)

**D-47 · 2026-12-05 · Phase 1 implementation choices** *(Implements D-27 to D-46; changes no approved behaviour)*
- **SQLAlchemy models are now the source of truth for the schema.** `backend/app/models/` defines the 7 tables; Alembic migration `0001` was generated from them and reviewed. `docs/design/schema_v1.sql` stays as a readable reference. A test fails if the models and migrations ever differ.
- **Enums generate the CHECK constraints** (`backend/app/models/enums.py`), so Python and PostgreSQL always allow the same values.
- **Extra integrity constraints added in the database** (they enforce rules already approved, as a last line of defence against code bugs):
  - a questionnaire total, category and positive flag exist only when its status is `SCORED` (D-38);
  - a scored PC-PTSD-5 must record `pcptsd5_cutoff_used`; exposure "No" must score 0 (D-41);
  - `safety_status` must match `safety_response`; `UNANSWERED` and `PREFER_NOT_TO_ANSWER` can only be `UNKNOWN` (D-38, D-40);
  - an ML reason exists only when the level is `INCONCLUSIVE`, and always then (D-35);
  - `alert_reasons` may only contain the 7 approved reasons; `NOT_SENT` always has a reason (D-43).
- **No constraint requires `notified_counselor_id`**, because deleting a counselor account sets it to NULL; such a constraint would block account deletion.
- **Password hashing uses `argon2-cffi` directly** instead of Passlib. Reason: Passlib is no longer maintained and has problems on Python 3.13. The algorithm is unchanged (Argon2id).
- **The first admin is created by `python -m app.seed.create_admin`, not by a migration.** Reason: migrations run in every environment, including throwaway test databases; a real account with a password does not belong there. The password is read from a Docker secret.
- **Item wording lives in one module**, `backend/app/seed/instruments.py`, used by seed migration `0002` and (later) by the API. Published punctuation is kept exactly, including the em dashes in PHQ-8 items 6 and 8; this is an exception to the "no em dashes" writing rule because instrument wording must not be changed. Sources are in `docs/design/instrument_sources.md`.
- **Fixed safety texts** (D-46) are defined once in the backend (`app/core/config.py`) and once in the frontend (`src/safetyText.ts`); screens import them and never write their own.
- **Docker Compose enforces D-45**: `read_only` root filesystem for api, worker and beat; `/scratch` tmpfs as `TMPDIR`; `audio_keys` as a tmpfs volume (uid 1000, mode 0700); core dumps off (`ulimits: core: 0`); the KEK as a Docker secret given only to api and worker; Beat gets no audio volumes and no KEK.
- **Postgres password** stays in the git-ignored `.env` (used by both the db service and `DATABASE_URL`); only the KEK and the admin password are Docker secrets.


**D-48 · 2026-12-05 · Phase 2 backend choices: auth, consent and admin rules** *(Implements UC-01, UC-02, UC-03, UC-09; adds one column, no table)*
- **Tokens:** signed JWT (HS256, PyJWT), 60 minutes, carrying only the user id, role and `token_version`. The signing key is `JWT_SECRET` in the git-ignored `.env` (32+ characters). If it is unset or too short, the API uses a random key kept only in memory (logins end when the API restarts). *(Changed 2026-12-06: the `jwt_secret` Docker secret was removed because a missing file stopped `docker compose up` on Windows setups.)*
- **Logout and deactivation revoke tokens at once** through a new column `users.token_version` (migration `0003`). Logout raises it, so it ends the user's sessions on every device. Reason: a real server-side logout without a token table (the model stays at 7 tables). Alternative rejected: a token denylist table.
- **Every request re-reads the user**, so a deactivated account is refused immediately.
- **Passwords:** at least 10 characters with a letter and a number (UC-01 "weak password gives a field error"). Login errors are generic; PENDING or DEACTIVATED is revealed only after a correct password. Unknown emails are checked against a dummy hash so timing does not reveal accounts.
- **Consent:** a participant's `consents` row is created at registration with nothing granted or shared. Granting must name the current policy version (`CONSENT_POLICY_VERSION`, default `1.0`), else `409 POLICY_VERSION_MISMATCH`. **Withdrawing consent also turns sharing off** under the D-44 rules. Linking and turning sharing on require consent (`409 CONSENT_REQUIRED`).
- **Sharing-off rules (D-44) apply to SEEN and REVIEWED items alike:** both keep their status and get `notification_access_revoked_at`. AWAITING_COUNSELOR becomes WITHDRAWN. The same rules run when consent is withdrawn or a different counselor is linked.
- **Invite codes:** `MS-XXXXX-XXXXX` from a 32-letter alphabet without 0/O and 1/I, case-insensitive on entry; created on APPROVE (or on ACTIVATE of a counselor who never had one).
- **Admin status changes:** APPROVE and REJECT only for PENDING counselors (REJECT gives DEACTIVATED, as there is no REJECTED status); ACTIVATE only from DEACTIVATED; DEACTIVATE from ACTIVE or PENDING. Other changes give `409 INVALID_STATUS_CHANGE`. An admin cannot change their own status.
- **Account deletion:** participants and counselors only (`409 ADMIN_DELETE_NOT_ALLOWED` for admins). Deleting a counselor makes their unseen items UNDELIVERABLE and turns sharing off for linked participants (the link clears through `ON DELETE SET NULL`). Audio key destruction is wired in Phase 3, when the audio store exists.
- **Added `GET /auth/me`** for the frontend (returns the user's own account fields only).
- Not done (open for the team): login rate limiting or lockout; email verification and password reset stay out of scope (Q14).

**D-49 · 2026-12-05 · Phase 2 frontend choices** *(Implements screens 1 to 4 and 9; changes no approved behaviour)*
- **Stack:** Vite + React 18 + TypeScript (from Phase 1) with **React Router 6**. Styling is **plain CSS ported from the mock-up `base.css`**, not Tailwind, so the screens match the approved mock-ups exactly with no extra build tooling. This settles the open part of Q13; Tailwind can still be added later if the team prefers.
- **Token storage:** `sessionStorage` (cleared when the tab closes, never in a URL). Any 401 clears it and returns to Login. Client route guards are for navigation only; the server checks every request.
- **After sign-up**, a participant is logged in and taken to Privacy to give consent; a counselor is sent to Login with a "waiting for approval" notice.
- **Counselor invite code** is shown on the counselor dashboard shell; `GET /auth/me` now returns `inviteCode` for counselors only.
- **Mock-up corrections:** the mock-ups predate D-27 and show an Anxiety AI estimate and "5 to 10 questions". The built screens follow the current design (AI estimates for Depression and PTSD only; 7 prompts plus PHQ-8, GAD-7 and PC-PTSD-5). Consent text names both, shows the escalation policy (D-43), and states that answers are never sent to outside AI services.
- **Destructive actions confirm first:** withdrawing consent, linking a different counselor, admin Reject and Deactivate (browser confirm); account deletion requires typing DELETE.
- Participant dashboard and counselor dashboard are **shells**: "Start check-in" is disabled until Phase 3; results, notifications and cases are empty states until later phases.

**D-50 · 2026-12-06 · Warm visual design for the frontend** *(Changes the "blue for main actions" style note in 02 §4; no behaviour change)*
- Requested by the team: a calm, warm look inspired by a reference wellness site, without copying it.
- **Palette:** terracotta accent `#a46a47` for main actions, cream background `#f8f1ec`, sand `#efe3da`, dark-brown feature panels `#2b211d`. All values are CSS variables in `frontend/src/styles.css`.
- **Type:** Libre Baskerville for headings (with italic emphasis words), Nunito Sans for text. Both are **bundled with the app** (`@fontsource`), so no request goes to an outside font server.
- **Patterns:** "• —— LABEL" section markers, a split Login and Sign Up layout with a dark panel explaining what MindSense is and is not, and a top strip showing the helplines and the disclaimer on every screen.
- **Unchanged on purpose:** the status colours keep their meaning (green for Low or Active, amber for Moderate, red for High or alerts, grey for Inconclusive or Deactivated), and all safety wording still comes only from `safetyText.ts`.
- MindSense has its own logo mark (a sprout in a circle) and its own text and imagery; nothing is taken from the reference site.

**D-51 · 2026-12-06 · Phase 3 implementation choices: check-in capture, screening job, audio** *(Implements UC-04, UC-05 (basic report), UC-11; adds columns and allowed values, no table)*
- **Skipped questionnaires** are stored in a new column `checkin_sessions.skipped_sections` (migration `0004`). Skipping deletes that questionnaire's partial answers; answering it again un-skips it.
- **AI estimates until Gate G1:** no validated model exists, so the job saves `INCONCLUSIVE` for Depression and PTSD with a new honest reason **`MODEL_UNAVAILABLE`** (or `INSUFFICIENT_TEXT` when there is no text at all), and `model_version = "none (models not yet trained: Gate G1)"`. The report says "The AI analysis isn't available yet in this version of MindSense. This is not a low result." Never Low (D-35). Alternative rejected: reusing `LOW_CONFIDENCE`, which would be untrue.
- **New error code `QUEUE_UNAVAILABLE`:** if Redis is down at submit, the session becomes FAILED with this code and the participant can retry.
- **Crisis lexicon is provisional** (`app/services/crisis.py`, about 30 phrases). Q7 stays open: the list must be reviewed with the supervisor or a counselor before release. A match only shows support and adds `CRISIS_LANGUAGE`; it never blocks.
- **Audio length:** WAV length is read from the file header. WebM (what browsers record) has no simple header length, so the recorder sends `durationS` and the server range-checks it (5 to 120 s); the audio pipeline (Mod-II) will re-check the real length with FFmpeg. Size is enforced while streaming (10 MB).
- **AudioCrypto:** AES-256-GCM per file with the response id as associated data; the data key is wrapped with the KEK (AES-GCM) and stored only as `audio_keys/<response_id>.key` (mode 0600). Erasure deletes the key first, then the file. If the KEK is missing, voice upload returns `503 STORAGE_ERROR` and the participant can type instead.
- **Erasure triggers built:** re-record, delete recording, cancel, account deletion (immediate), and the hourly `cleanup.delete_expired_audio` (24 h after `finished_at`, or 24 h after upload for never-submitted sessions). A missing key at processing time fails the session with `AUDIO_KEY_LOST`; retry is refused with a message to start a new check-in.
- **The screening job** follows 03 §8.1: idempotency guard with `SELECT ... FOR UPDATE`, independent scoring, alert reasons, `NotificationService.decide` (no path skips the sharing check), one insert with `ON CONFLICT (session_id) DO NOTHING`. Database errors retry up to 3 times with backoff; other errors fail with `MODEL_ERROR`. Speech-to-text, audio features and SHAP come with Mod-I, Mod-II and Mod-VI.
- **`GET /results/{id}` is built now** for the participant (owner only), so a check-in ends in a real report. The PDF, history and counselor access come in later phases.
- **The backend Dockerfile now reads its dependency list from `pyproject.toml`.** Reason: the hard-coded list had fallen behind (missing `pyjwt` and `email-validator`), which broke the API container on Windows.
- **UI:** one wellbeing prompt per screen; each questionnaire on one screen with "Skip this questionnaire"; PC-PTSD-5 shows the five items only after exposure Yes; the safety question has three large buttons and a small "Continue without answering" link; the crisis panel follows the fixed order in frontend_result_states §5. The recorder's button says "Stop recording" so it cannot be confused with "Stop check-in".

**D-52 · 2026-12-08 · Phase 4 before Gate G1: speech to text, text cleaning, sufficiency rule** *(Mod-I; no new table or column)*
- **Speech to text:** self-hosted **faster-whisper** (a CPU build of OpenAI's open Whisper weights), model `base.en` by default, `language="en"` forced, VAD filter on. It runs inside the worker; no audio or text leaves the server. Weights download once into the `whisper_models` volume (`WHISPER_LOCAL_FILES_ONLY=true` for an offline server). Reason for `base.en`: it fits the 60 s CPU budget for a voice check-in; the size is re-checked in the performance tests (Phase 9). Alternative rejected: `openai-whisper` with PyTorch (much larger image, slower on CPU).
- **No plaintext audio on disk:** the decrypted recording is decoded straight from memory (PyAV), so it never touches disk, not even `/scratch`. This is stricter than 03 §8.3 requires.
- **Usable transcript:** a segment counts only if `no_speech_prob < 0.6`, `avg_logprob > -1.0` and `compression_ratio < 2.4` (Whisper's defaults; re-checked during validation, 03 §7.1). Transcripts are saved in `responses.transcript_text`, apart from typed text (D-35), and a retry never transcribes twice.
- **Text cleaning** is light (Unicode normalizing, spacing, non-speech tags such as `[BLANK_AUDIO]`), so app text stays close to the DAIC-WOZ training text; the preparation script uses the same rules.
- **Sufficiency rule (03 §7.2) is now live** with a **placeholder `NLP_MIN_WORDS = 20`**. Below it the AI estimates are INCONCLUSIVE with `INSUFFICIENT_TEXT`; at or above it they stay INCONCLUSIVE with `MODEL_UNAVAILABLE` until a model exists. Never Low. The real value comes from the experiment in 03 §7.3 after Gate G1.
- **The crisis lexicon now also runs on transcripts** (adds `CRISIS_LANGUAGE` to the report and the notification decision). Typed text is still checked at once while answering.
- **If the speech model cannot load,** the check-in still completes with its questionnaire scores; the transcript stays empty and the AI estimate is INCONCLUSIVE. Reason: questionnaire results and crisis help must never depend on an optional model. The worker logs a warning.
- **`ml/text/prepare_daicwoz.py`** turns DAIC-WOZ transcripts and labels into one JSON line per participant (participant speech only), with a `truncate` helper for the 03 §7.3 experiment. It may only be run after Gate G1; output goes to the git-ignored `ml/data/`.
- **Dependency pin:** `av<16`, because faster-whisper 1.2 fails with PyAV 16 and later.

**D-53 · 2026-12-08 · "Dusk Garden" visual theme and shorter copy** *(Replaces the D-50 palette and fonts; no behaviour change)*
- Requested by the team: a less generic, more distinctive look, and much less text on every page.
- **Palette:** warm paper `#f5efe4`, deep pine `#1f4b45` for structure and feature panels, apricot `#ee9b5b` for main actions, plum `#5e3a64` for links and avatars, brick `#b8442e` for High and destructive actions. Status colours keep their risk meaning.
- **Type:** Fraunces for headings, Inter for text, both bundled with `@fontsource` (no outside font server).
- **Shape:** pill navigation, buttons and options; 22 px rounded cards.
- **Copy:** headings and subtitles cut to a few words; the full screening notice on Privacy is folded into "Read the screening notice" (open by default until consent is given). Safety texts (D-46), helplines, the escalation policy and instrument wording are unchanged.
- The HTML mock-ups in `docs/ui-mockups/` use the same theme; the dashboard mock-up now keeps AI estimates and questionnaires separate (D-34) with no anxiety AI estimate (D-27).

**D-54 · 2026-12-08 · Phase 5 before Gate G1: audio preprocessing, quality score and features (Mod-II)** *(Implements 03 §7.1 audio inputs; adds 4 columns to `responses`, no table)*
- **Where it runs:** in the screening task, in the same loop as speech to text. Each recording is decrypted **once, in memory only**; decoding (PyAV/FFmpeg, 16 kHz mono), speech detection and feature extraction all work on in-memory arrays. No plaintext audio touches disk or logs (D-45).
- **Speech detection:** webrtcvad, mode 2, 30 ms frames; frames below about -60 dBFS never count as speech.
- **Quality score Q:** weighted geometric mean of three sub-scores, each 0 to 1: SNR (5 dB gives 0, 25 dB gives 1; weight 0.5), speech ratio (50% or more gives 1; weight 0.25), clipping (2% clipped samples or more gives 0; weight 0.25). A geometric mean means one very bad part rejects the clip. **Weights and ranges are placeholders** to re-check during validation.
- **Rejection (03 §7.1):** a recording is valid only if Q ≥ 0.45 **and** it has ≥ 5 s of detected speech. Features are computed and stored **only** for valid recordings (a CHECK constraint enforces this).
- **Features:** the 88 eGeMAPS v02 functionals (openSMILE), MFCC 1 to 13 mean and std, spectral centroid, bandwidth, rolloff, flatness and zero-crossing rate (librosa), and pause features from VAD (count, mean and total length, pauses per minute, mean speech run). Computed on speech frames only. Stored as JSONB in `responses.audio_features`; `audio_quality`, `audio_speech_s` and `audio_valid` beside it (migration `0005`).
- **No effect on results yet:** there is no audio model before Gate G1, so AI estimates stay INCONCLUSIVE. Fusion (Phase 6) will use `audio_valid` for the text-only fallback.
- **Retention:** features are numbers, not audio; they are kept under consent and deleted with the account, like transcripts (03 §8.3).
- **If a library is missing,** the check-in still completes and the columns stay NULL. Config switch: `AUDIO_ANALYSIS_ENABLED`.
- **Tests** use synthetic vowel-like signals only (no real voices): silence, clean, noisy, clipped and too-short cases, the eGeMAPS pitch value, decoding at 8 kHz, pipeline storage and the database constraints.
- Alternatives: weighted average for Q (rejected: a silent or very noisy clip could still pass); Silero VAD (heavier, needs PyTorch); storing features in a separate table (not allowed, 7 tables only).

**D-55 · 2026-12-09 · SRDS v2.1 draft for adaptive assessment (pending supervisor approval)**
- `docs/srds/MindSense_SRDS_v2.1.docx` is SRDS v2 with tracked changes (author "Claude (draft)"), so the team can accept or reject each change in Word.
- Adds sections 3.1.7 Adaptive Assessment, 3.1.8 Safety Support and 3.1.9 Longitudinal Memory and Scheduling (SFR-027 to SFR-041, Tables 3.7 to 3.9). Old Tables 3.7 to 3.19 are renumbered 3.10 to 3.22.
- Anxiety is shown from GAD-7 only. ML indicators cover Depression and PTSD. Questionnaire scores stay separate from indicators.
- Adds UC-12 Manage Remembered Information and UC-13 Get Support Now to the use case summary. Their fully dressed tables, the UC-04 rewrite and the diagrams (use case, sequence, ERD) are not done yet.
- Not final until the supervisor approves, including the two new tables this needs (amends the 7-table rule).
