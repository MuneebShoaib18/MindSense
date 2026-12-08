# 06: Open Questions and Risks

Check this list before making assumptions. When a question is answered, record the decision in 04, then mark the question **Resolved (D-xx)** here.

## Open questions
| ID | Question | Why it matters | Suggested default (if the team agrees) |
|---|---|---|---|
| Q1 | ~~**Anxiety labels.**~~ **Resolved (D-27):** GAD-7 questionnaire, no anxiety model in V1. DAIC-WOZ gives depression (PHQ-8) and PTSD (PCL-C) labels, and EATD-Corpus gives depression only. Where do the training labels for **Anxiety** come from? | Without labels the anxiety model cannot be trained or evaluated | Find a labelled anxiety corpus, or collect a small labelled set using the GAD-7, or report anxiety as experimental |
| Q2 | ~~**Language.**~~ **Resolved (D-29):** English only. English only, or Urdu and Roman Urdu too? EATD-Corpus is Chinese. | Affects the STT model size, the text model, the lexicon and evaluation | English first; Whisper is multilingual, so Urdu can be added later |
| Q3 | **Dataset access.** Has the DAIC-WOZ agreement been submitted and the data received? **Rule set by D-28: no training until confirmed.** Record the dates here. | Blocks Phases 4 to 6 | Apply early; build the platform phases while waiting |
| Q4 | **Resolved (D-36: Celery + Redis, Celery Beat)** ~~**Background job library.** The principle is decided (D-30: async queue + worker); which library?~~ | | |
| Q5 | **Fusion weights** (w_t, w_a for Depression and PTSD): fixed values not chosen | Mod-III output | Fit on DAIC-WOZ validation splits after Gate G1 |
| Q6 | ~~**Question bank**~~ **Resolved (D-31):** 7 wellbeing prompts. (5 to 10 prompts across domains such as sleep and energy, mood, worry, trauma reminders) not written | Needed for check-in and model inputs | Draft from PHQ-9, GAD-7 and PCL-5 themes in open-ended wording; supervisor review |
| Q7 | **Crisis lexicon** content and source | Safety flag correctness | Curated list plus tests; review with the supervisor or a counselor |
| Q8 | Class diagram composition diamonds (D-21): keep or remove? | The reviewer earlier criticized the arrow types | Ask the supervisor |
| Q9 | Need `reviewed_at`, note history, or more than one counselor per participant? | The 7-table ERD (D-18) does not support these | Keep the current scope; add columns only with a logged decision |
| Q10 | Hosting target (university server, cloud VM, or local demo machine) and GPU availability | Performance targets and deployment | Docker Compose on a CPU VM; GPU optional |
| Q11 | Ethics approval and consent wording; data retention period for text and results | Real participants in the usability study | Ask the supervisor about the department's process |
| Q12 | Helpline numbers (Umang 0311-7786264, 1122): verified for the release region? | Safety | Re-verify before demo or release |
| Q13 | **Resolved (D-49: Vite + React + TypeScript, React Router, plain CSS from the mock-ups)** ~~Frontend tooling: Vite or Next.js? TypeScript?~~ | Repository setup | Vite + React 18 + TypeScript + Tailwind |
| Q14 | Email verification and password reset: not in the SRDS scope | Security expectation | Out of scope unless the supervisor asks |
| Q15 | **Resolved (D-33: EATD-Corpus excluded from V1)** ~~**EATD-Corpus is Mandarin.** Under English only (D-29), drop it, or use it only for audio-feature experiments?~~ | | |
| Q16 | **Resolved (D-34: PHQ-8 and PC-PTSD-5 added; PCL-5 future only)** ~~Also add validated **PHQ-8** (depression) and a **PTSD screen** (PC-PTSD-5, 5 items, or PCL-5, 20 items) alongside the ML results, as was done for anxiety?~~ | | |
| Q17 | **Resolved (D-32: standard GAD-7 categories; 10 or above is a positive screen)** ~~GAD-7 total to MindSense level mapping~~ | | |
| Q18 | **Resolved (D-35: Inconclusive on insufficient text; minimum set by validation)** ~~Minimum input for a COMPLETED report when typed text is optional (D-31). What if Text mode has frequency answers and GAD-7 but little or no text?~~ | | |
| Q19 | Should the wellbeing frequency answers appear on the report and in trends (as "your answers"), given they are not clinically scored? | UI and report design | Show them as a plain summary of answers, clearly labelled as not a score |
| Q20 | **Resolved (D-38: skip whole questionnaires; safety question optional, UNKNOWN when unanswered)** ~~Can a participant **skip a whole questionnaire** (PHQ-8, GAD-7, PC-PTSD-5)? (Pro...~~ | | |
| Q21 | **Resolved (D-39: PHQ-8 ≥ 10; category and positive flag stored separately)** ~~Should **PHQ-8 ≥ 10** show the "further evaluation recommended" message and rais...~~ | | |
| Q22 | **Resolved (D-40: final wording; No / Yes / Prefer not to answer)** ~~**Safety question wording** (Proposed in 03 §6.4, based on PHQ-9 item 9)...~~ | | |
| Q23 | **Resolved (D-41 (PC-PTSD-5 public domain per VA, configurable cut-off) and D-42 (per-file keys, cryptographic erasure))** ~~**PC-PTSD-5 usage terms**, and the **crypto-shredding** method for secure audio ...~~ | | |
| Q24 | **Resolved (D-43: consent-gated in-app notifications; crisis guidance always on screen)** ~~Should **Review-level reasons** (questionnaire positives, ML High) create counse...~~ | | |

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Dataset application not submitted or approved in time (D-28 gate) | Medium | High | Submit in Phase 1; build platform and GAD-7 features first; prepare pipelines with dummy data |
| Model accuracy too low on small datasets | Medium | High | Report calibrated results honestly; Inconclusive band; text-only fallback |
| Dataset access delay (DAIC-WOZ) | Medium | High | Start platform work first; use public samples for pipeline tests |
| Voice screening slower than 60 s on CPU | Medium | Medium | Smaller Whisper model (base or small), GPU option, asynchronous processing |
| Domain mismatch (DAIC-WOZ interviews vs short check-in answers; accents) | High | Medium | Report limits honestly; minimum text set by validation; ML shown as a preliminary estimate, separate from the questionnaires |
| PC-PTSD-5 and other research cut-offs may not fit MindSense users | High | Medium | Configurable cut-off; limitation text on the report, PDF, SRDS and thesis; no claims of population validity |
| A participant assumes a counselor is watching after a crisis answer | Medium | High | Disclosed escalation policy; per-result notification status; crisis panel always says "not monitored in real time" and gives 1122 |
| Users read the AI estimate as a diagnosis | Medium | High | Separate sections, disclaimers, Inconclusive never Low, questionnaire categories described as screening ranges |
| Celery or Redis outage leaves sessions stuck in SUBMITTED | Low | Medium | acks_late, retries, a periodic check for stale SUBMITTED or PROCESSING sessions, and a manual retry endpoint |
| Privacy breach of sensitive data | Low | Very high | Server-side sharing checks, admin data block, encryption, 24 h audio deletion, tests for 403s |
| Harm from a wrong "Low" result | Low | High | Non-diagnostic notices, Inconclusive band, helplines on every report |
| Scope creep from document reformatting | Medium | Medium | SRDS v2 frozen; changes only through the decision log |
