# 02: Requirements (from SRDS v2, 2026-12-05)

Requirement IDs `SFR-xxx` and use case IDs `UC-xx` are stable. Use them in code, tests and commits.
All functional requirements are written from the **user's perspective** (team decision, 2026-12-04).

> **V1 requirement changes after SRDS v2 (finalized 2026-12-05, D-27 to D-43). These override the tables below until the SRDS v2.1 update is made.**
> - English only (D-29). EATD-Corpus is excluded; ML training and validation use DAIC-WOZ only, after Gate G1 (D-28, D-33).
> - The **validated questionnaires** PHQ-8, GAD-7 and PC-PTSD-5, plus a separate **safety question**, are added to the check-in (D-34). Their scores are shown **separately** from ML estimates and never combined.
> - Questionnaires are **skippable as a whole**; partial ones produce no score; each is processed independently. The safety question is **optional** (No / Yes / Prefer not to answer); unanswered or declined gives **UNKNOWN** (D-38, D-40).
> - Counselor notifications are **in-app only** and require sharing on plus an ACTIVE linked counselor. Crisis guidance is always shown on screen (D-43).
> - Audio uses **per-file encryption and cryptographic erasure** (D-42).
> - **ML predictions cover Depression and PTSD only.** Anxiety comes from GAD-7 only (D-27).
> - The ML predictions are **INCONCLUSIVE when there is not enough text** from typed answers or the voice transcript; INCONCLUSIVE is never Low. The minimum text length is set by validation (D-35).
> - Asynchronous processing with Celery and Redis; submit returns 202 (D-30, D-36).
>
> Updated or new requirements (add to the SRDS in v2.1):
> | ID | Requirement | Description | UC |
> |---|---|---|---|
> | SFR-012 (changed) | Answer by Voice | In Voice mode, the participant shall be able to record, stop, play back and re-record a 5 to 120 second spoken answer for each wellbeing prompt. | UC-04 |
> | SFR-013 (changed) | Optional Typed Answer | The participant shall be able to add an optional typed answer (up to 400 words) to each wellbeing prompt. | UC-04 |
> | SFR-016 (changed) | Automatic Screening | After submission, the participant shall receive the questionnaire scores and the AI estimates for Depression and PTSD automatically. The AI estimates shall be Inconclusive when there is not enough text. | UC-10 |
> | SFR-017 (changed) | View AI Estimates | The participant shall see an AI estimate (Low, Moderate, High or Inconclusive, with a confidence label) for Depression and PTSD, labelled as a preliminary estimate. | UC-05 |
> | SFR-018 (changed) | View Key Factors | The participant shall see up to three reasons behind each AI estimate, marked Text or Voice. | UC-05 |
> | SFR-027 (new) | Frequency Answers | The participant shall select a frequency answer (Never, Rarely, Sometimes, Often, Almost Always) for each of the 7 wellbeing prompts. These answers are not used to calculate any score. | UC-04 |
> | SFR-028 (new) | PHQ-8 Questionnaire | The participant shall be able to complete or skip the PHQ-8. A completed PHQ-8 shall show the total (0 to 24), its category (Minimal, Mild, Moderate, Moderately severe, Severe) and, separately, a positive-screen message at 10 or above. A partly completed PHQ-8 shall not be scored. | UC-04, UC-05 |
> | SFR-029 (new) | GAD-7 Questionnaire | The participant shall be able to complete or skip the GAD-7. A completed GAD-7 shall show the total (0 to 21), its category (Minimal, Mild, Moderate, Severe) and, separately, a positive-screen message at 10 or above. A partly completed GAD-7 shall not be scored. | UC-04, UC-05 |
> | SFR-030 (new) | PC-PTSD-5 Questionnaire | The participant shall be able to complete or skip the PC-PTSD-5: first the trauma-exposure question (No completes it with score 0), then five yes/no questions. The total (0 to 5) and whether it meets the configurable cut-off (default 4) shall be shown with a limitation note. | UC-04, UC-05 |
> | SFR-031 (new) | Safety Question | The participant shall be invited, but not required, to answer a separate safety question (No, Yes or Prefer not to answer). Yes shall show support guidance and helplines immediately. An unanswered or declined question shall be recorded as Unknown. | UC-04, UC-10 |
> | SFR-032 (new) | Processing Status | After submitting, the participant shall see the processing status, and the report shall open when screening is complete. | UC-04, UC-10 |
> | SFR-033 (new) | Separate Results | The report shall show the questionnaire scores and the AI estimates in separate sections, without any combined score. | UC-05 |
> | SFR-034 (new) | Counselor Notifications | When sharing is on and the linked counselor is active, the counselor shall receive an in-app notification for crisis answers, positive questionnaire screens and High AI estimates. The counselor shall be able to see and review these notifications. | UC-07 |
> | SFR-035 (new) | Notification Transparency | The participant shall see whether a counselor was notified about each result (and why not, if not), and shall see the escalation policy explaining that MindSense is not monitored in real time. | UC-03, UC-05 |

## 1. Functional requirements (26)

### 1.1 Authentication and Role Management (Mod-IV)
| ID | Requirement | Description | UC |
|---|---|---|---|
| SFR-001 | User Registration | Participants and counselors create an account (name, email, password) after confirming they are 18+. Counselors also enter a license number and institution. | UC-01 |
| SFR-002 | Login and Logout | Log in with email and password; log out at any time. | UC-02 |
| SFR-003 | Role-Based Access | Each user sees only the pages and data allowed for their role. | UC-02 |
| SFR-004 | Counselor Verification | The admin checks license details and approves or rejects a counselor. | UC-09 |
| SFR-005 | User Management | The admin activates or deactivates accounts without seeing any answers, recordings, results or notes. | UC-09 |

### 1.2 Consent and Privacy (Mod-IV)
| ID | Requirement | Description | UC |
|---|---|---|---|
| SFR-006 | Give Consent | Read the non-diagnostic notice and give consent before any check-in. | UC-03 |
| SFR-007 | Link Counselor | Link a verified counselor by entering their invite code. | UC-03 |
| SFR-008 | Control Sharing | Turn sharing on or off at any time; the counselor loses access immediately when it is off. | UC-03, UC-07 |
| SFR-009 | Delete Account | Permanently delete the account and all screening records. | UC-03 |
| SFR-010 | Audio Deletion | Voice recordings are deleted automatically within 24 hours after the check-in completes. | UC-11 |

### 1.3 Virtual Check-in (Mod-V, Mod-IV)
| ID | Requirement | Description | UC |
|---|---|---|---|
| SFR-011 | Start Check-in | Choose Voice or Text mode; one question at a time, with a helpline banner. | UC-04 |
| SFR-012 | Answer by Voice | Record, stop, play back and re-record a 5 to 120 second answer per question. | UC-04 |
| SFR-013 | Answer by Typing | Type a 15 to 400 word answer per question. | UC-04 |
| SFR-014 | Switch to Typing | Switch to typing at any question without losing earlier voice answers. | UC-04 |
| SFR-015 | Submit Check-in | Submit the completed check-in for screening. | UC-04, UC-10 |

### 1.4 Screening and Report (Mod-I, II, III, VI)
| ID | Requirement | Description | UC |
|---|---|---|---|
| SFR-016 | Automatic Screening | The result arrives automatically after submission; if the voice is unclear, the text alone is used. | UC-10 |
| SFR-017 | View Risk Levels | Low, Moderate, High or Inconclusive, with a confidence label, for Depression, Anxiety and PTSD. | UC-05 |
| SFR-018 | View Key Factors | The top 3 reasons for each result, marked Text or Voice, in simple language. | UC-05 |
| SFR-019 | Help Resources | The non-diagnostic notice and helplines appear on every report, shown prominently on High risk or crisis signs. | UC-05, UC-10 |
| SFR-020 | Download PDF | Download the report as a PDF. | UC-05 |

### 1.5 Progress Tracking (Mod-VI)
| ID | Requirement | Description | UC |
|---|---|---|---|
| SFR-021 | View History | List past check-ins and filter by date or mode. | UC-06 |
| SFR-022 | View Trends | Trend chart; with 2 or more check-ins, notable rises or drops are highlighted. | UC-06 |

### 1.6 Counselor Review (Mod-IV, Mod-V)
| ID | Requirement | Description | UC |
|---|---|---|---|
| SFR-023 | View Consented Cases | A searchable list of linked participants with sharing on. | UC-07 |
| SFR-024 | Review Reports and Trends | Open shared reports and trends. | UC-05, UC-06, UC-07 |
| SFR-025 | Mark Alert Reviewed | See flagged high-risk alerts and mark them reviewed. | UC-07 |
| SFR-026 | Add Review Notes | Private notes on shared reports; admins cannot see them. | UC-08 |

## 2. Use cases (11)
| ID | Use Case | Actor | Includes / Extends |
|---|---|---|---|
| UC-01 | Register | Participant, Counselor | None |
| UC-02 | Login & Logout | Participant, Counselor, Admin | None |
| UC-03 | Manage Consent & Sharing | Participant | Extend: Link Counselor, Delete Account |
| UC-04 | Perform Virtual Check-in | Participant | Extend: Type Answer Instead |
| UC-05 | View Screening Report | Participant (Counselor if sharing is on) | Extend: Export Summary PDF |
| UC-06 | Track Longitudinal Progress | Participant (Counselor if sharing is on) | None |
| UC-07 | Review Consented Cases | Counselor | Extend: Mark Alert Reviewed |
| UC-08 | Add Counselor Review Notes | Counselor | None |
| UC-09 | Manage Users & Verify Counselors | Admin | Extend: Approve Counselor, Reject Counselor, Deactivate User |
| UC-10 | Run Multimodal Screening | System | Include: Analyze Text, Analyze Audio, Fuse & Calibrate Scores |
| UC-11 | Delete Expired Audio | System | None |

Key exception flows to implement:
- **UC-01:** duplicate email gives an error; a weak password gives a field error.
- **UC-02:** wrong credentials return 401 with a generic message; PENDING or DEACTIVATED accounts return 403 with a status message.
- **UC-03:** a wrong invite code or an unverified counselor means nothing is linked.
- **UC-04:** a clip under 5 s or over 10 MB means re-record or type.
- **UC-05, UC-07:** a counselor without sharing gets 403.
- **UC-08:** an empty note or sharing turned off means the note is not saved.
- **UC-09:** an admin cannot deactivate themself; an admin reading results or notes gets 403.
- **UC-10:** low audio quality means text-only scoring; both inputs unusable means FAILED with no partial result.
- **UC-11:** a delete failure is logged and retried in the next run.

## 3. Non-functional requirements

### Performance
1. Page loads and ordinary actions complete within **2 s** under normal load.
2. Text check-in screening completes in **5 s or less**.
3. Voice check-in (5 to 10 answers) screening completes in **60 s or less on CPU**, with a target of 30 s or less on GPU.
4. The web app's first load takes **under 3 s**.
5. The system supports **20 or more concurrent users** and **5 or more parallel screenings**.
6. Audio deletion runs as a background job and does not slow down the UI.

### Safety
- Every check-in screen, report and PDF says "preliminary screening, not a medical diagnosis".
- High risk or crisis signs show the helplines clearly: **Umang Helpline 0311-7786264** and **1122**. These numbers must be re-verified before release.
- Only users aged 18+ can register.
- Text-only fallback is used when needed; with no usable input, the participant is asked to retry (never shown a wrong result).
- A weak result gives **Inconclusive**, never Low.

### Security
- Passwords are hashed with Argon2id or bcrypt.
- Users get a signed JWT and role checks on every route.
- A counselor reads data only when sharing is on. Admins are blocked from all screening data.
- HTTPS/TLS everywhere; audio is encrypted at rest and deleted within 24 h.
- Uploads are checked for type, length (5 to 120 s) and size (10 MB or less).
- Account deletion removes all of the user's records.
- All AI runs on the project server, with no third-party AI APIs.
- **Notification withdrawal (D-44):** sharing off withdraws unseen notifications; seen ones cannot be recalled but access ends; re-enabling sharing never resends.
- **No implied monitoring (D-46):** crisis text says MindSense is not monitored in real time and that no counselor or emergency team is automatically alerted to respond.
- **Consent-gated notifications (D-43):** counselor notifications, including for crisis answers, require `sharing_enabled = TRUE` and an ACTIVE linked counselor. No code path may skip this check. Crisis guidance on screen never depends on sharing.
- **Voluntary disclosure (D-38, D-40):** questionnaires and the safety question can be skipped. Unanswered safety becomes UNKNOWN, never safe.
- **Audio protection (D-42):**
  - per-file AES-256-GCM keys, wrapped by a key-encryption key kept in a secret, and stored **only in a RAM keystore**, never in the database or backups (D-45);
  - cryptographic erasure (key destroyed, then file deleted) within the retention period;
  - plaintext audio only in RAM or tmpfs (read-only containers, `TMPDIR` on tmpfs, no core dumps);
  - no audio in backups, logs or queue messages.

### Quality attributes
- **Reliability:** audio problems never crash a check-in or lose answers, and all database updates are transactional.
- **Availability:** 99% outside maintenance; jobs queue when the system is busy.
- **Usability:**
  - one question per screen and an instant "Type answer instead";
  - plain-language results;
  - responsive layout, WCAG 2.1 AA, and a **SUS score of 70 or more**.
- **Maintainability:** six separate packages, with versioned database migrations; model and lexicon updates need no schema change.
- **Portability:** Chrome, Edge and Firefox on desktop and mobile; the backend runs in Docker on Windows or Linux.
- **Scalability:** screening runs as background jobs, and workers or a GPU can be added.
- **Testability:**
  - unit tests per module;
  - model metrics (Macro-F1, ROC-AUC, calibration error) on DAIC-WOZ and EATD-Corpus before each release;
  - every explanation traceable to its SHAP values.

## 4. UI screens (SRDS v2 Figures 3.13 to 3.21)
1. Login
2. Sign Up (role tabs, license fields for counselors, 18+ and non-diagnostic checkboxes)
3. Participant Dashboard
4. Consent & Privacy Settings
5. Virtual Check-in, Voice mode (progress bar, timer up to 02:00, sound level, Record/Stop/Play/Re-record, "Type answer instead")
6. Screening Result
7. History & Progress (circle markers for Voice, square markers for Text)
8. Counselor Dashboard (alert bar, consented participants list, case panel, Mark Reviewed, Counselor Note)
9. Admin User Management (pending counselors with Approve/Reject; all users with Activate/Deactivate)

Visual style:
- top navigation (Dashboard, Check-in, History, Privacy);
- warm cream base, with terracotta for main actions and dark-brown feature panels (D-50);
- status colours: green for Low or Active, amber for Moderate, red for High or alerts, grey for Inconclusive or Deactivated.

The HTML mock-ups for screens 1 to 4 and 9 were generated during documentation and can be used as layout references.
