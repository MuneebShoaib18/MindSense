# MindSense V1: API Contract

**Status:** design reference, updated 2026-12-05 for decisions D-27 to D-46. Base path: `/api/v1`. JSON uses **camelCase** (Proposed).

**General rules:**
- Every protected route needs `Authorization: Bearer <jwt>`.
- The server checks the role, ownership and (for counselors) `consents.sharing_enabled = TRUE` with the matching `counselor_id` on **every** request. There is no exception, including for crisis data (D-43).
- Admin routes never return check-in answers, transcripts, audio, results, notifications or notes.
- Error body: `{ "error": { "code": "STRING_CODE", "message": "Plain English message." } }`.
- Never put answers, transcripts, notes or audio in logs or Celery/Redis messages; messages carry IDs only.

## 1. Auth (UC-01, UC-02)
| Method | Path | Body | Success | Errors |
|---|---|---|---|---|
| POST | `/auth/register` | `{ fullName, email, password, role: "PARTICIPANT"\|"COUNSELOR", isAdult: true, licenseNo?, institution? }` | `201 { userId, status: "ACTIVE"\|"PENDING" }` | 409 `EMAIL_EXISTS`, 422 `VALIDATION_ERROR` |
| POST | `/auth/login` | `{ email, password }` | `200 { token, role, status }` | 401 `INVALID_CREDENTIALS` (generic), 403 `ACCOUNT_PENDING` / `ACCOUNT_DEACTIVATED` |
| POST | `/auth/logout` | none | `204` (ends all of the user's sessions, D-48) | none |
| GET | `/auth/me` | none | `200 { userId, fullName, email, role, status, inviteCode }` (`inviteCode` for counselors only) | 401 `NOT_AUTHENTICATED` |

Any protected route without a valid, current token gives 401 `NOT_AUTHENTICATED`; the wrong role gives 403 `ACCESS_DENIED`. Validation errors give 422 `VALIDATION_ERROR` with `fields: [ { field, message } ]` (values are never echoed). Passwords need 10+ characters with a letter and a number (D-48).

## 2. Consent, privacy and escalation policy (UC-03)
| Method | Path | Body | Success | Errors |
|---|---|---|---|---|
| GET | `/privacy/consent` | none | `200` with the body below | none |
| PUT | `/privacy/consent` | `{ isGranted, policyVersion }` | `200` (same shape). Withdrawing consent also turns sharing off (D-48). | 409 `POLICY_VERSION_MISMATCH` |
| POST | `/privacy/link` | `{ inviteCode, sharingEnabled }` | `200` (same shape). Linking a different counselor applies the "sharing off" rules to the old counselor's notifications; the new counselor receives no old notifications (D-44). | 404 `INVALID_INVITE_CODE`, 409 `COUNSELOR_UNAVAILABLE`, 409 `CONSENT_REQUIRED` |
| PATCH | `/privacy/sharing` | `{ sharingEnabled }` | `200` (same shape). **Off:** `AWAITING_COUNSELOR` becomes `WITHDRAWN`; `SEEN` items keep their status and get `notificationAccessRevokedAt` (they cannot be recalled); counselor access ends at once. **On:** restores read access only; **never resends or recreates** notifications (D-44). | 409 `NO_COUNSELOR_LINKED`, 409 `CONSENT_REQUIRED` |
| DELETE | `/account` | `{ confirm: true }` | `204` (cascade delete; audio keys destroyed and files deleted at once) | 422 `CONFIRMATION_REQUIRED`, 409 `ADMIN_DELETE_NOT_ALLOWED` |

`GET /privacy/consent` returns:
```json
{ "isGranted": true, "policyVersion": "1.0", "currentPolicyVersion": "1.0", "sharingEnabled": true,
  "counselor": { "name": "...", "institution": "...", "available": true } | null,
  "escalationPolicy": "MindSense is not monitored in real time and is not an emergency service. No counselor or emergency team is automatically alerted to respond. If you share results with a linked counselor, an item is placed on their MindSense dashboard for crisis answers, positive questionnaire screens and High AI estimates, and they may not see it for some time. If you turn sharing off, no new items are placed and unseen items are withdrawn. If you are in danger, call 1122 now." }
```
The escalation policy text is shown at consent time, in Privacy Settings and in the crisis panel (D-43).

## 3. Check-in (UC-04)
**Item set per session:**
- 7 wellbeing prompts (frequency answer required; optional text; voice in Voice mode);
- PHQ-8, GAD-7 and PC-PTSD-5, each **skippable as a whole** (D-38);
- the safety question, **strongly encouraged but optional** (D-38, D-40).

| Method | Path | Body | Success | Errors |
|---|---|---|---|---|
| POST | `/checkins` | `{ inputMode: "VOICE"\|"TEXT" }` | `201 { sessionId, status: "IN_PROGRESS", sections }` (each section: `instrument, stem, skippable, options[], attribution, items[]`) | 403 `CONSENT_REQUIRED` |
| GET | `/checkins/{id}` | none | `200 { sessionId, status, inputMode, skipped, answers, texts, audio, sections }` (own sessions only; D-51) | 404 |
| PUT | `/checkins/{id}/answers` | `{ answers: [ { itemCode, value } ] }` (batch upsert) | `200 { saved, crisis }` | 409 `SESSION_LOCKED`, 422 `INVALID_VALUE` |
| PUT | `/checkins/{id}/sections/{instrument}/skip` | `{ skipped: true\|false }` (PHQ8, GAD7, PCPTSD5, SAFETY) | `200` | 422 `NOT_SKIPPABLE` (WELLBEING) |
| PUT | `/checkins/{id}/texts/{itemCode}` | `{ text }` (wellbeing only, at most 400 words) | `200 { saved, crisis }` | 422 `TEXT_TOO_LONG` |
| POST | `/checkins/{id}/audio/{itemCode}` | multipart `file` (audio/webm or audio/wav) and `durationS` (required for WebM; WAV length is read from the header, D-51). Voice mode only (409 `NOT_VOICE_MODE`); 503 `STORAGE_ERROR` if the audio store is unavailable. Encrypted while streaming in, with a new per-file key kept only in the RAM keystore (D-45); plaintext is never written to persistent disk. | `201 { saved, durationS }` | 422 `AUDIO_TOO_SHORT` (<5 s), `AUDIO_TOO_LONG` (>120 s), `AUDIO_TOO_LARGE` (>10 MB), `AUDIO_BAD_TYPE` |
| DELETE | `/checkins/{id}/audio/{itemCode}` | none | `204` (re-record; old key destroyed, file deleted) | none |
| PATCH | `/checkins/{id}/submit` | none | **`202 { sessionId, status: "SUBMITTED", warnings }`** | 422 `INCOMPLETE_CHECKIN` (`missing`: wellbeing frequency answers only), 409 `ALREADY_SUBMITTED` |
| GET | `/checkins/{id}/status` | none | `200 { status, resultId?, errorCode?, attempts }` | none |
| POST | `/checkins/{id}/retry` | none (only when `FAILED`) | `202 { status: "SUBMITTED" }` | 409 `NOT_FAILED` |
| POST | `/checkins/{id}/cancel` | none (only when `IN_PROGRESS`) | `204` (audio keys destroyed, files deleted) | none |

**Item values:**
- `FREQUENCY_5`: 0 to 4 (wellbeing).
- `FREQUENCY_4`: 0 to 3 (PHQ-8, GAD-7).
- `YES_NO`: 0 or 1 (PC-PTSD-5).
- `SAFETY_1` (`YES_NO_DECLINE`): 0 = No, 1 = Yes, 2 = Prefer not to answer.
- PC-PTSD-5: if `PCPTSD5_EXPOSURE = 0`, the five symptom items are not shown and must not be sent.

**`crisis` flag:** the answer and text endpoints return `crisis: true` immediately when `SAFETY_1 = 1` (Yes) or when the saved text matches the crisis lexicon. The UI shows the crisis panel at once, **whatever the sharing setting** (D-43).

**Submit validation (synchronous, under 1 s):**
- Requires consent and all 7 wellbeing frequency answers.
- Does **not** require the questionnaires or the safety question.
- Returns `warnings`, for example `["SAFETY_UNANSWERED", "PHQ8_INCOMPLETE"]`, so the UI can show a last gentle reminder.
- Then sets `SUBMITTED` and enqueues `screening.screen_session(sessionId)` **after the commit**.

## 4. Results, report, history (UC-05, UC-06)
| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/results/{resultId}` | `200` with the body below | 403 `ACCESS_DENIED`, 404 |
| GET | `/results/{resultId}/pdf` | `200 application/pdf` (same sections, disclaimers and limitations) | 403 |
| GET | `/history?from=&to=&mode=` | `200 { sessions: [...], trends: { questionnaire: {...}, ml: {...} } }` (separate series; only SCORED questionnaires plotted) | 403 |

`GET /results/{id}` response:
```json
{
  "resultId": "...", "sessionId": "...", "createdAt": "...", "inputMode": "VOICE",
  "disclaimer": "MindSense provides preliminary screening only. It is not a medical diagnosis.",
  "safety": {
    "status": "YES_REPORTED | NO_REPORTED | UNKNOWN",
    "crisis": true,
    "crisisReasons": ["SAFETY_QUESTION_YES", "CRISIS_LANGUAGE"],
    "note": "The safety question is a support prompt, not a risk assessment.",
    "helplines": [ {"name": "Umang Helpline", "phone": "0311-7786264"}, {"name": "Rescue", "phone": "1122"} ]
  },
  "questionnaires": {
    "phq8":    { "status": "SCORED",     "total": 12, "max": 24, "category": "MODERATE", "positiveScreen": true },
    "gad7":    { "status": "SKIPPED",    "total": null, "max": 21, "category": null, "positiveScreen": null },
    "pcptsd5": { "status": "INCOMPLETE", "total": null, "max": 5, "traumaExposure": true, "positiveScreen": null, "cutoffUsed": 4,
                 "limitation": "This cut-off comes from research in other populations and may not apply to you." },
    "attribution": "PHQ-8 and GAD-7: Kroenke, Spitzer, Williams and colleagues. PC-PTSD-5: Prins et al., National Center for PTSD."
  },
  "ml": {
    "label": "AI analysis of your words and voice (preliminary estimate)",
    "depression": { "level": "MODERATE", "confidence": "HIGH", "factors": [ {"rank": 1, "modality": "TEXT", "label": "..."} ] },
    "ptsd":       { "level": "INCONCLUSIVE", "reason": "INSUFFICIENT_TEXT | LOW_CONFIDENCE | MODEL_UNAVAILABLE", "confidence": null, "factors": [] },
    "anxietyNote": "Anxiety is assessed with the GAD-7 questionnaire only in this version.",
    "textSource": "TRANSCRIPT", "audioUsed": true, "modelVersion": "..."
  },
  "counselorNotification": {
    "status": "NOT_REQUIRED | NOT_SENT | AWAITING_COUNSELOR | SEEN | REVIEWED | WITHDRAWN | UNDELIVERABLE",
    "reason": "SHARING_OFF | NO_COUNSELOR_LINKED | COUNSELOR_UNAVAILABLE | null",
    "counselorName": "...", "createdAt": "...", "seenAt": null, "accessRevokedAt": null
  }
}
```

**Rules:**
- `status` is per questionnaire. `SKIPPED` and `INCOMPLETE` have **no score, category or positive flag** (D-38). Each questionnaire is independent.
- `positiveScreen`: PHQ-8 ≥ 10 (D-39), GAD-7 ≥ 10 (D-32), PC-PTSD-5 ≥ `cutoffUsed` (D-41). The category and the positive flag are separate fields.
- `safety.status`:
  - `NO_REPORTED` is shown neutrally, **never** as "safe" or "low risk";
  - `UNKNOWN` covers both unanswered and "Prefer not to answer" (D-40).
- There is never a combined or average score.

## 5. Counselor (UC-07, UC-08): every route requires sharing on and the counselor to be the linked, ACTIVE counselor
| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/counselor/notifications` | `200 { notifications: [ { resultId, participantId, participantName, reasons, crisis, createdAt, status } ] }`. Crisis first, then newest. **Returning an item sets `AWAITING_COUNSELOR` to `SEEN`** and `notification_seen_at`. | none |
| GET | `/counselor/cases?search=` | `200 { cases: [ { participantId, name, lastCheckIn, openNotifications } ] }` | none |
| GET | `/counselor/cases/{participantId}` | `200 { results: [...same shape as GET /results...], trends }` | 403 `ACCESS_DENIED` |
| PATCH | `/counselor/alerts/{resultId}` | `{ status: "REVIEWED" }` gives `200` (`alert_status` and `notification_status` become REVIEWED) | 403 |
| PUT | `/counselor/results/{resultId}/note` | `{ note }` (non-empty) gives `200` | 403, 422 `EMPTY_NOTE` |

## 6. Admin (UC-09): account data only
| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/admin/users?role=&status=&search=` | `200 { users: [ { id, fullName, email, role, status, licenseNo?, institution?, createdAt } ] }` | none |
| PATCH | `/admin/users/{id}` | `{ action: "APPROVE"\|"REJECT"\|"ACTIVATE"\|"DEACTIVATE" }` gives `200`. APPROVE creates `inviteCode`. **Deactivating a counselor** sets their `AWAITING_COUNSELOR` notifications to `UNDELIVERABLE` (reason `COUNSELOR_UNAVAILABLE`). | 404 `USER_NOT_FOUND`, 409 `CANNOT_DEACTIVATE_SELF`, 409 `INVALID_STATUS_CHANGE` (D-48 transition rules) |
| any | `/results/*`, `/counselor/*` | not available | 403 `ACCESS_DENIED` |
