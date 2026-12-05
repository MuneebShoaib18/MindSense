# MindSense V1: Frontend States for Check-in, Processing, Results and Notifications

**Status:** design reference, updated 2026-12-05 for decisions D-30 to D-46.

**Principles:**
1. Every result screen, card and PDF shows: **"MindSense provides preliminary screening only. It is not a medical diagnosis."**
2. Questionnaire scores and AI estimates are shown in **separate sections** and are never combined.
3. INCONCLUSIVE, SKIPPED, INCOMPLETE and UNKNOWN are **never** shown as, or coloured like, Low or Safe.
4. Never imply that someone is watching in real time, or that a counselor or emergency team has responded (D-43, D-46). Banned phrases: "help is on the way", "we have alerted", "someone will contact you", "your counselor will contact you", "you are being monitored", "a counselor is reviewing this now", "you are safe".
5. Banned UI words: "diagnosis" (except in the disclaimer), "Student", "Professional", and "safe" or "no risk" about a person. To suggest follow-up, say "a counselor or doctor".
6. English only.

## 1. Check-in flow states
| State | Trigger | UI |
|---|---|---|
| `CONSENT_REQUIRED` | No consent yet | Consent notice **including the escalation policy text** (API §2) with Accept; blocks the check-in |
| `IN_PROGRESS · wellbeing` | Session created | One prompt per screen: frequency buttons (required), optional text box (at most 400 words, live word count), and in Voice mode the recorder (5 to 120 s, timer, sound level, Play, Re-record) plus "Type answer instead" |
| `IN_PROGRESS · questionnaires` | Wellbeing done | PHQ-8, then GAD-7, then PC-PTSD-5, each with its published stem and options and a progress bar. **"Skip this questionnaire"** is always available (D-38). Leaving one half-done shows: "This questionnaire is not finished, so it won't be scored. Finish it or skip it." |
| `PC-PTSD-5 flow` | Within PC-PTSD-5 | First the trauma-exposure question. **No** completes the screen (score 0) and hides the 5 items. **Yes** shows the 5 yes/no items (D-41). |
| `IN_PROGRESS · safety` | Questionnaires done or skipped | Its own screen, **prominent and encouraged, not forced** (D-38, D-40). Intro: "This question helps us show you the right support. You can choose not to answer." Wording (D-40) with three large buttons: **No · Yes · Prefer not to answer**. "Continue without answering" is a small link; it opens a gentle note with helplines and records UNKNOWN. |
| **`CRISIS_PANEL`** (overlay, any time) | API returns `crisis: true` (safety answer Yes, or crisis words in text) | Shown **at once, whatever the sharing setting**. Content: supportive message, helplines (Umang Helpline 0311-7786264; Rescue 1122), "If you are in immediate danger, call 1122 now.", and the **escalation policy** sentence matching the participant's actual sharing state (see §5). The participant can continue or stop. |
| `REVIEW` | All sections done | Summary: each questionnaire shown as Completed, Skipped or Not finished; the safety question as Answered or Not answered (the answer itself is not shown here). Submit button. |
| `SUBMITTING` | Submit pressed | If the API returns `warnings` such as SAFETY_UNANSWERED, one gentle reminder: "You haven't answered the safety question. You can go back or continue." Then submit. |

## 2. Processing states (async, D-30 and D-36): the "Analyzing your check-in" screen
The client polls `GET /checkins/{id}/status` every 2 to 3 s.

| `status` | UI |
|---|---|
| `SUBMITTED` | "Your check-in is in the queue..." |
| `PROCESSING` | "Analyzing your answers. This usually takes under a minute." Helplines stay in the footer. |
| `COMPLETED` | Open the report |
| `FAILED` | "We couldn't finish analyzing this check-in." with **Try again** and **Go to dashboard**. No partial results. |
| Client wait > 120 s | "This is taking longer than usual. Your report will appear in History when it's ready." Polling continues. |
| Network error | Retry polling with backoff: "Reconnecting..." |

## 3. Report layout (`GET /results/{id}`)
Order on screen and in the PDF:
1. **Disclaimer bar** (always).
2. **Safety section:**
   - `crisis = true`: red banner with helplines and the escalation-policy sentence.
   - `YES_REPORTED`: always crisis.
   - `NO_REPORTED`: **no badge and no "safe" wording**; helplines stay in the support card.
   - `UNKNOWN`: neutral grey note: "You didn't answer the safety question. Support is always available:" plus the helplines.
   - A small print line always appears: "The safety question is a support prompt, not a risk assessment."
3. **Counselor notification line** (§5).
4. **Section A: Validated questionnaire scores.** "Standard screening questionnaires. Scores show screening ranges, not diagnoses."
5. **Section B: AI analysis of your words and voice (preliminary estimate).** "An experimental estimate. It may be wrong and is shown separately from the questionnaires."
6. Support resources, attribution line, Download PDF.

### Section A cards (each independent, D-38)
| Card | State | Display |
|---|---|---|
| PHQ-8 | `SCORED` | "12 / 24 · Moderate" with a scale bar (Minimal 0 to 4 · Mild 5 to 9 · Moderate 10 to 14 · Moderately severe 15 to 19 · Severe 20 to 24). A **separate** positive-screen line if ≥ 10: "Positive screen: talking to a counselor or doctor for further evaluation is recommended. This is not a diagnosis." |
| GAD-7 | `SCORED` | "8 / 21 · Mild" with a scale bar (Minimal 0 to 4 · Mild 5 to 9 · Moderate 10 to 14 · Severe 15 to 21); positive-screen line if ≥ 10 |
| PC-PTSD-5 | `SCORED` | "4 / 5". If ≥ cutoff: "Meets the screening cut-off used for further evaluation." Limitation line always: "This cut-off comes from research in other populations and may not apply to everyone." Exposure No: "Score 0: no exposure to a very stressful event was reported." |
| Any | `SKIPPED` | Grey: "You skipped this questionnaire." No score, scale or flag. |
| Any | `INCOMPLETE` | Grey: "This questionnaire wasn't finished, so it wasn't scored." No score, scale or flag. |

### Section B cards (Depression and PTSD only)
| State | Display |
|---|---|
| `LOW` / `MODERATE` / `HIGH` | Level + confidence badge + up to 3 "Key contributing factors" (tagged Text or Voice) + source note |
| `INCONCLUSIVE · INSUFFICIENT_TEXT` | Grey: "Not enough text to analyze. This is not a low result." |
| `INCONCLUSIVE · LOW_CONFIDENCE` | Grey: "The analysis wasn't confident enough to give an estimate. This is not a low result." |
| Anxiety note | "Anxiety is assessed with the GAD-7 questionnaire only in this version." |

**Colours:**
- Section A: a neutral blue scale bar; the text carries the meaning.
- Section B: green for Low, amber for Moderate, red for High.
- Grey for INCONCLUSIVE, SKIPPED, INCOMPLETE and UNKNOWN.
- Red for the crisis banner.

## 4. History and trends
- Separate charts: **questionnaire scores** (only SCORED points; skipped or incomplete leave a gap, never a zero) and **AI estimates** (INCONCLUSIVE shown as hollow grey markers with no value).
- Circle markers for Voice, square markers for Text.
- Notable-change flags apply to AI series only.

## 5. Counselor notification: participant-facing transparency (D-43)
A single line on the report and in the crisis panel, chosen by `counselorNotification.status`:

| Status / reason | Text shown to the participant |
|---|---|
| `NOT_REQUIRED` | (no line) |
| `AWAITING_COUNSELOR` or `SEEN` | "Because you share results, an item was placed on {name}'s MindSense dashboard. This is not an emergency alert. No one is monitoring it in real time, and your counselor may not see it for some time." |
| `SEEN` + access revoked | "Your counselor saw this notification before you turned sharing off. They can no longer open your results." |
| `REVIEWED` | "Your counselor marked this result as reviewed in MindSense." |
| `NOT_SENT · SHARING_OFF` | "No counselor was notified because sharing is off. You can change this in Privacy Settings." |
| `NOT_SENT · NO_COUNSELOR_LINKED` | "No counselor was notified because you haven't linked one." |
| `NOT_SENT · COUNSELOR_UNAVAILABLE` or `UNDELIVERABLE` | "Your linked counselor isn't available right now, so they haven't been notified. Please use the helplines or contact your counseling office." |
| `WITHDRAWN` | "You turned sharing off, so this result is no longer visible to your counselor." |

The crisis panel **always** shows, in this order:
1. the supportive message;
2. the helplines (Umang Helpline 0311-7786264; Rescue 1122);
3. **"MindSense is not monitored in real time. No counselor or emergency team is automatically alerted to respond. If you are in danger, call 1122 now."**;
4. only then, the notification line above (D-46).

Turning sharing back on never resends old notifications, so no old line ever changes back to "placed on dashboard" (D-44).

## 6. Counselor views
- A fixed note on the counselor dashboard: "Participants are told MindSense is not monitored in real time. Follow your institution's own procedures for urgent concerns." (D-46)
- **Notifications list** (dashboard top): crisis items first (red: `SAFETY_QUESTION_YES`, `CRISIS_LANGUAGE`), then review items (amber: questionnaire positives, AI High), newest first. Opening the dashboard marks the listed items SEEN.
- **Case panel:** the same two-section layout as the participant report. The safety status is shown as "Yes reported", "No reported" or "Not answered"; "No reported" is never shown as safe. It also has Mark Reviewed and the private note.
- If sharing is turned off or the counselor is no longer linked, API calls return 403. Show "This participant has stopped sharing results." and remove the items.

## 7. PDF summary
The PDF has the same sections, wording, disclaimers, limitation lines, attribution and notification line. It adds the generation date and `modelVersion`. It contains no counselor notes.
