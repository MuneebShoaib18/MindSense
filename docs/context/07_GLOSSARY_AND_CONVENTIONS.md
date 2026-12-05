# 07: Glossary and Conventions

## Glossary
| Term | Meaning |
|---|---|
| Participant | An adult (18+) who does check-ins. Never call them "Student" or "User" in UI text. |
| Counselor | A verified counselor (approved by the Admin) who sees results only with sharing on. Never "Professional". |
| Admin | Manages accounts; never sees screening data. |
| System | Internal actor for background work (screening, audio deletion). |
| Check-in / CheckInSession | One sitting: 7 wellbeing prompts (frequency answer, optional text, voice in Voice mode), then PHQ-8, GAD-7, PC-PTSD-5 and the safety question, in VOICE or TEXT mode. |
| Wellbeing prompts | The 7 fixed check-in questions (D-31). Not a clinical instrument; never scored clinically. |
| Frequency answer | Never, Rarely, Sometimes, Often or Almost Always (stored 0 to 4). |
| PHQ-8 | Validated 8-item depression questionnaire, 0 to 24: Minimal, Mild, Moderate, Moderately severe, Severe. It has no suicidal-ideation item. |
| GAD-7 | Validated 7-item anxiety questionnaire, 0 to 21: Minimal, Mild, Moderate, Severe; 10 or above is a positive screen. The only anxiety result in V1. |
| PC-PTSD-5 | PTSD screen: a trauma-exposure question, then (if Yes) 5 yes/no items; 0 to 5; configurable cut-off (default 4). Public domain according to the VA; attribution and limitation required. |
| PCL-5 | 20-item PTSD checklist; future counselor-level assessment only, not in V1. |
| Safety question | A separate, optional question (No / Yes / Prefer not to answer) about thoughts of self-harm. Yes shows support guidance at once. It is a support prompt, not a risk assessment (D-40). |
| Safety status | YES_REPORTED, NO_REPORTED or UNKNOWN (unanswered or declined). NO_REPORTED is never "safe"; UNKNOWN is never "no". |
| Questionnaire status | SCORED, SKIPPED or INCOMPLETE (partial; never scored). |
| Positive screen | A questionnaire total at or above its cut-off (PHQ-8 10, GAD-7 10, PC-PTSD-5 configurable, default 4). Stored separately from the category; never a diagnosis. |
| Counselor notification | An in-app item for the linked counselor, created only when sharing is on and the counselor is ACTIVE. Statuses: NOT_REQUIRED, NOT_SENT, AWAITING_COUNSELOR, SEEN, REVIEWED, WITHDRAWN, UNDELIVERABLE. |
| Escalation policy | The disclosed statement that MindSense is not monitored in real time, how counselor notifications work, and to call 1122 in danger. |
| Cryptographic erasure | Destroying a file's own encryption key (then deleting the file), so any copy is unreadable. |
| KEK (key-encryption key) | A master key, kept as a Docker secret, that wraps (encrypts) each recording's own key. It never encrypts audio directly (D-45). |
| RAM keystore | The `audio_keys` tmpfs volume where wrapped per-recording keys live. It is in memory only, never backed up, and empty after a restart (D-45). |
| `/scratch` | The RAM-only temporary folder (`TMPDIR`) in api and worker; the only place decrypted audio may exist, briefly (D-45). |
| `AUDIO_KEY_LOST` | Session error when the server restarted before a voice session was processed; the voice answers must be re-recorded (D-45). |
| Banned phrases | Wording that suggests monitoring or a response (for example "help is on the way", "we have alerted", "you are safe"). Never used in the UI, PDF or docs (D-46). |
| Alembic migration | One numbered, versioned change to the database structure or seed data (`backend/alembic/versions/`). Never edit a migration that has been shared; add a new one. |
| CHECK constraint | A rule inside PostgreSQL that refuses invalid rows (for example a score on an INCOMPLETE questionnaire), even if application code has a bug (D-47). |
| Questionnaire score vs AI estimate | Always shown in separate sections; never averaged or combined. |
| Text sufficiency | Enough usable typed or transcript text for the NLP models; the minimum is set by validation (`NLP_MIN_WORDS`). |
| Validated instrument | A published questionnaire used unmodified: PHQ-8, GAD-7, PC-PTSD-5. |
| Async screening | Submit returns 202; a Celery worker runs the pipeline; status is kept in PostgreSQL; the client polls it (D-30, D-36). |
| Response | The answer to one question (typed text and/or an audio path). |
| Screening result | Risk levels for Depression, Anxiety and PTSD, plus confidence, safety flag and alert status. |
| AI estimate level | LOW, MODERATE, HIGH or INCONCLUSIVE (Depression and PTSD ML only). INCONCLUSIVE is never Low. |
| Confidence | HIGH or LOW per condition, from agreement × signal quality. |
| Explanation factor | One of the top 3 SHAP-based reasons for an AI estimate (Depression or PTSD), tagged TEXT or AUDIO. Questionnaires have no factors. |
| Safety flag | TRUE when crisis words are detected. |
| Alert | `alert_status = PENDING` for High risk or a crisis flag; the counselor marks it REVIEWED. |
| Invite code | A unique code created when the admin approves a counselor; participants enter it to link. |
| Sharing | `consents.sharing_enabled`; the participant can turn it on or off at any time. |
| Mod-I to Mod-VI | The six project modules (see 01). |
| SFR-xxx / UC-xx | Requirement and use case IDs from SRDS v2. |

## Naming conventions (Proposed)
- Database: snake_case plural table names (`checkin_sessions`), snake_case columns, UUID primary keys, upper-case enum values.
- Python: PEP 8; services named after the SRDS components (`AuthService`, `ConsentService`, `CheckInService`, `ScreeningOrchestrator`, `ReportService`, `CounselorService`, `AdminService`, `TextAnalyzer`, `AudioAnalyzer`, `FusionEngine`, `Explainer`, `TrendService`).
- API: `/api/v1/...`, nouns in the plural, JSON in camelCase or snake_case (choose one and log it as a decision).
- Frontend: components in PascalCase; screen names match the SRDS (Login, SignUp, Dashboard, Privacy, CheckIn, Result, History, CounselorDashboard, AdminUsers).
- Commits: `feat(UC-04): voice recorder with 120 s limit (SFR-012)`.

## Writing rules (UI copy and documents)
- **English only** (D-29).
- Simple, calm, supportive English; short sentences.
- No em dashes. Use "5 to 10" for ranges, not "5–10".
- Always "preliminary screening", never "diagnosis" (except in "not a medical diagnosis"). Questionnaire categories are "screening ranges".
- To suggest follow-up, write "a counselor or doctor" (never "professional").
- Never describe a person as "safe" or at "no risk", and never imply someone is monitoring in real time.
- Requirements from the user's perspective: "The participant shall be able to ...".
- SRDS formatting: Times New Roman body, justified; Heading 1 at 14 pt on a dark banner; Heading 2 at 12 pt; table captions above tables; figure captions (bold italic) below figures.

## UI colours and status labels
Green for Low or Active · Amber for Moderate · Red for High or alerts · Grey for Inconclusive or Deactivated · Blue for main actions and for Voice badges.
