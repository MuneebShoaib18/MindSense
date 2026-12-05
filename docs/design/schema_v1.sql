-- MindSense V1 database schema (PostgreSQL 14+)
-- Status: DESIGN REFERENCE, updated 2026-12-05 for decisions D-27 to D-46.
-- Since Phase 1 (D-47) the SQLAlchemy models in backend/app/models/ are the source of truth and the
-- real schema is created by Alembic (backend/alembic/versions/). This file is a readable reference.
-- The models add extra CHECK constraints that enforce approved rules (see D-47), e.g. totals only when
-- SCORED, safety_status matching safety_response, ML reason only when INCONCLUSIVE.
-- Still 7 tables (decision D-18).

CREATE EXTENSION IF NOT EXISTS pgcrypto;  -- gen_random_uuid()

-- 1. USERS: participants, counselors, admins (role column)
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name       TEXT        NOT NULL,
    email           TEXT        NOT NULL UNIQUE,
    password_hash   TEXT        NOT NULL,                       -- Argon2id
    role            TEXT        NOT NULL CHECK (role IN ('PARTICIPANT','COUNSELOR','ADMIN')),
    status          TEXT        NOT NULL CHECK (status IN ('ACTIVE','PENDING','DEACTIVATED')),
    license_no      TEXT        NULL,                           -- counselors only
    institution     TEXT        NULL,                           -- counselors only
    invite_code     TEXT        NULL UNIQUE,                    -- created when a counselor is approved
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 2. CONSENTS: one row per participant; holds the linked counselor and the sharing switch
CREATE TABLE consents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    participant_id  UUID        NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    counselor_id    UUID        NULL REFERENCES users(id) ON DELETE SET NULL,
    policy_version  TEXT        NOT NULL,
    is_granted      BOOLEAN     NOT NULL DEFAULT FALSE,
    sharing_enabled BOOLEAN     NOT NULL DEFAULT FALSE,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. QUESTIONS: wellbeing prompts and validated instrument items in one bank
CREATE TABLE questions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    instrument      TEXT        NOT NULL CHECK (instrument IN ('WELLBEING','PHQ8','GAD7','PCPTSD5','SAFETY')),
    item_code       TEXT        NOT NULL UNIQUE,                -- e.g. WB1..WB7, PHQ8_1..PHQ8_8, GAD7_1..GAD7_7,
                                                                -- PCPTSD5_EXPOSURE, PCPTSD5_1..PCPTSD5_5, SAFETY_1
    answer_type     TEXT        NOT NULL CHECK (answer_type IN ('FREQUENCY_5','FREQUENCY_4','YES_NO','YES_NO_DECLINE')),
        -- FREQUENCY_5 (wellbeing, NOT scored): Never=0, Rarely=1, Sometimes=2, Often=3, Almost Always=4
        -- FREQUENCY_4 (PHQ-8, GAD-7): Not at all=0, Several days=1, More than half the days=2, Nearly every day=3
        -- YES_NO (PC-PTSD-5): No=0, Yes=1
        -- YES_NO_DECLINE (safety question SAFETY_1, D-40): No=0, Yes=1, Prefer not to answer=2
    allows_text     BOOLEAN     NOT NULL DEFAULT FALSE,         -- TRUE only for wellbeing prompts (optional typed answer)
    allows_voice    BOOLEAN     NOT NULL DEFAULT FALSE,         -- TRUE only for wellbeing prompts (Voice mode)
    domain          TEXT        NULL,                           -- mood, anxiety, sleep, interest, trauma, functioning, safety
    prompt_text     TEXT        NOT NULL,                       -- validated items: exact published wording, unmodified
    display_order   INT         NOT NULL,
    is_active       BOOLEAN     NOT NULL DEFAULT TRUE
);

-- 4. CHECKIN_SESSIONS: one check-in; also the persistent task-status record (D-36)
CREATE TABLE checkin_sessions (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    participant_id        UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    input_mode            TEXT        NOT NULL CHECK (input_mode IN ('VOICE','TEXT')),
    status                TEXT        NOT NULL CHECK (status IN
                              ('IN_PROGRESS','SUBMITTED','PROCESSING','COMPLETED','FAILED','CANCELLED')),
    task_id               TEXT        NULL,                     -- Celery task id of the latest attempt
    attempts              SMALLINT    NOT NULL DEFAULT 0,
    error_code            TEXT        NULL,                     -- set when FAILED: MODEL_ERROR, TIMEOUT, STORAGE_ERROR, AUDIO_KEY_LOST
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    submitted_at          TIMESTAMPTZ NULL,
    processing_started_at TIMESTAMPTZ NULL,
    finished_at           TIMESTAMPTZ NULL                      -- when COMPLETED/FAILED/CANCELLED; starts the 24 h audio clock
);
CREATE INDEX ix_sessions_participant ON checkin_sessions(participant_id, created_at DESC);

-- 5. RESPONSES: one row per answered item
CREATE TABLE responses (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id          UUID        NOT NULL REFERENCES checkin_sessions(id) ON DELETE CASCADE,
    question_id         UUID        NOT NULL REFERENCES questions(id),
    answer_value        SMALLINT    NULL,                       -- selected option (see answer_type)
    answer_text         TEXT        NULL,                       -- optional typed text (wellbeing only, at most 400 words)
    transcript_text     TEXT        NULL,                       -- Whisper transcript of the voice answer (English)
    audio_path          TEXT        NULL,                       -- encrypted raw audio file; NULL after deletion
    audio_duration_s    REAL        NULL,
    audio_deleted_at    TIMESTAMPTZ NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (session_id, question_id)
);
CREATE INDEX ix_responses_audio_pending ON responses(created_at) WHERE audio_path IS NOT NULL;
-- Audio keys (D-45): each file's AES-256-GCM data key is wrapped by the KEK and kept ONLY in the RAM keystore
-- (tmpfs volume audio_keys, entry name = responses.id). No key material is ever stored in this database.
-- Cryptographic erasure = delete the keystore entry, then the encrypted file.

-- 6. SCREENING_RESULTS: questionnaire scores and ML predictions, stored SEPARATELY (D-34); never combined
CREATE TABLE screening_results (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id              UUID        NOT NULL UNIQUE REFERENCES checkin_sessions(id) ON DELETE CASCADE,  -- idempotency guard
    -- Validated questionnaires (D-34, D-38, D-39, D-41). Each is processed independently.
    -- *_status: SCORED (all items answered), SKIPPED (whole questionnaire skipped), INCOMPLETE (partly answered; NO score)
    phq8_status             TEXT        NOT NULL CHECK (phq8_status IN ('SCORED','SKIPPED','INCOMPLETE')),
    phq8_total              SMALLINT    NULL CHECK (phq8_total BETWEEN 0 AND 24),          -- NULL unless SCORED
    phq8_category           TEXT        NULL CHECK (phq8_category IN ('MINIMAL','MILD','MODERATE','MODERATELY_SEVERE','SEVERE')),
    phq8_positive           BOOLEAN     NULL,                    -- total >= 10; stored separately from the category (D-39)
    gad7_status             TEXT        NOT NULL CHECK (gad7_status IN ('SCORED','SKIPPED','INCOMPLETE')),
    gad7_total              SMALLINT    NULL CHECK (gad7_total BETWEEN 0 AND 21),
    gad7_category           TEXT        NULL CHECK (gad7_category IN ('MINIMAL','MILD','MODERATE','SEVERE')),
    gad7_positive           BOOLEAN     NULL,                    -- total >= 10 (D-32)
    pcptsd5_status          TEXT        NOT NULL CHECK (pcptsd5_status IN ('SCORED','SKIPPED','INCOMPLETE')),
    pcptsd5_trauma_exposure BOOLEAN     NULL,                    -- FALSE gives total 0 and status SCORED
    pcptsd5_total           SMALLINT    NULL CHECK (pcptsd5_total BETWEEN 0 AND 5),
    pcptsd5_positive        BOOLEAN     NULL,                    -- total >= pcptsd5_cutoff_used
    pcptsd5_cutoff_used     SMALLINT    NULL,                    -- configurable cut-off (PCPTSD5_CUTOFF, default 4) at scoring time
    -- Safety question (D-38, D-40): voluntary; not a validated risk assessment
    safety_response         TEXT        NOT NULL CHECK (safety_response IN ('NO','YES','PREFER_NOT_TO_ANSWER','UNANSWERED')),
    safety_status           TEXT        NOT NULL CHECK (safety_status IN ('NO_REPORTED','YES_REPORTED','UNKNOWN')),
        -- YES gives YES_REPORTED; NO gives NO_REPORTED (never displayed as "safe"); PREFER_NOT_TO_ANSWER or UNANSWERED gives UNKNOWN
    -- ML predictions (preliminary research estimates; Depression and PTSD only, D-27)
    ml_depression_level     TEXT        NOT NULL CHECK (ml_depression_level IN ('LOW','MODERATE','HIGH','INCONCLUSIVE')),
    ml_depression_confidence TEXT       NULL CHECK (ml_depression_confidence IN ('HIGH','LOW')),
    ml_depression_prob      REAL        NULL,                   -- calibrated probability; NULL when INCONCLUSIVE
    ml_depression_reason    TEXT        NULL CHECK (ml_depression_reason IN ('INSUFFICIENT_TEXT','LOW_CONFIDENCE')),  -- set only when INCONCLUSIVE
    ml_ptsd_level           TEXT        NOT NULL CHECK (ml_ptsd_level IN ('LOW','MODERATE','HIGH','INCONCLUSIVE')),
    ml_ptsd_confidence      TEXT        NULL CHECK (ml_ptsd_confidence IN ('HIGH','LOW')),
    ml_ptsd_prob            REAL        NULL,
    ml_ptsd_reason          TEXT        NULL CHECK (ml_ptsd_reason IN ('INSUFFICIENT_TEXT','LOW_CONFIDENCE')),
    text_source             TEXT        NOT NULL CHECK (text_source IN ('TYPED','TRANSCRIPT','BOTH','NONE')),
    audio_used              BOOLEAN     NOT NULL DEFAULT FALSE,
    model_version           TEXT        NOT NULL,               -- e.g. "text-dep-1.0+audio-dep-1.0+cal-2027-01"; for reproducibility
    -- Safety signals and alert reasons (computed for every result, shown to the participant)
    crisis_language_flag    BOOLEAN     NOT NULL DEFAULT FALSE, -- crisis lexicon match in typed text or transcript
    alert_reasons           TEXT[]      NOT NULL DEFAULT '{}',  -- see 03 §8.2
    -- Counselor notification (D-43): in-app only; created ONLY if sharing_enabled AND linked counselor is ACTIVE
    alert_status            TEXT        NOT NULL CHECK (alert_status IN ('NONE','PENDING','REVIEWED')),  -- counselor-side review state
    notification_status     TEXT        NOT NULL CHECK (notification_status IN
                                ('NOT_REQUIRED',        -- no alert reasons
                                 'NOT_SENT',            -- reasons exist but notifying is not allowed or not possible (see reason)
                                 'AWAITING_COUNSELOR',  -- visible on the counselor dashboard, not yet seen
                                 'SEEN',                -- the counselor's dashboard loaded it
                                 'REVIEWED',            -- the counselor marked it reviewed
                                 'WITHDRAWN',           -- the participant turned sharing off before review
                                 'UNDELIVERABLE')),     -- the counselor became PENDING or DEACTIVATED before seeing it
    notification_reason     TEXT        NULL CHECK (notification_reason IN
                                ('SHARING_OFF','NO_COUNSELOR_LINKED','COUNSELOR_UNAVAILABLE')),
    notified_counselor_id   UUID        NULL REFERENCES users(id) ON DELETE SET NULL,
    notification_created_at TIMESTAMPTZ NULL,
    notification_seen_at    TIMESTAMPTZ NULL,
    notification_access_revoked_at TIMESTAMPTZ NULL,         -- sharing off or unlink after SEEN; seen items cannot be recalled (D-44)
    -- Counselor review (D-18)
    counselor_note          TEXT        NULL,
    reviewed_by             UUID        NULL REFERENCES users(id) ON DELETE SET NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 7. EXPLANATION_FACTORS: top 3 SHAP reasons per ML condition (questionnaires have no SHAP factors)
CREATE INDEX ix_results_counselor_notifications ON screening_results(notified_counselor_id, notification_status);

CREATE TABLE explanation_factors (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    result_id           UUID        NOT NULL REFERENCES screening_results(id) ON DELETE CASCADE,
    condition           TEXT        NOT NULL CHECK (condition IN ('DEPRESSION','PTSD')),
    modality            TEXT        NOT NULL CHECK (modality IN ('TEXT','AUDIO')),
    feature_label       TEXT        NOT NULL,                   -- fixed plain-English phrase from the phrase list
    contribution_weight REAL        NOT NULL,                   -- L1-normalized
    rank                SMALLINT    NOT NULL CHECK (rank BETWEEN 1 AND 3)
);

-- Seed requirements (Alembic data migration):
--   7 wellbeing prompts WB1..WB7 (D-31 wording, FREQUENCY_5, allows_text, allows_voice)
--   PHQ-8 (8 items), GAD-7 (7 items): exact published wording from the official source, FREQUENCY_4
--   PC-PTSD-5: exposure item + 5 items, exact published wording and attribution (National Center for PTSD), YES_NO
--   SAFETY_1: "Over the past few weeks, have you had thoughts that you would be better off dead, or thoughts of
--             hurting yourself in some way?" (D-40), YES_NO_DECLINE
--   one ADMIN user (password from environment, never committed)
