# 01: Project Overview

## Identity
- **Name:** MindSense: A Multimodal Text and Speech-Based AI System for Mental Health Screening
- **Type:** Final Year Project, BS Computer Science (BCS)
- **Institution:** COMSATS University Islamabad, Wah Campus, Department of Computer Science
- **Session:** 2023-2027
- **Team:** Muneeb Shoaib Bajwa (FA23-BCS-080), Saad Zaffar Laghari (FA23-BCS-169)
- **Supervisor:** Ms. Samra Siddiqui
- **Standards followed:** IEEE Std 830-1998 (SRS) and IEEE Std 1016-2009 (SDD)

## Problem
Mental health screening mostly uses self-report forms: PHQ-9 for depression, GAD-7 for anxiety and PCL-5 for PTSD. These forms have several weaknesses:
- they suffer from recall bias, socially expected answers and form fatigue;
- they ignore **how a person sounds**, even though depression and anxiety change the voice measurably (flatter pitch, slower speech, longer pauses, less loudness variation);
- wellness apps are mostly mood journals, with no voice analysis, no confidence check and no safe link to a counselor;
- research prototypes (DAIC-WOZ, EATD-Corpus) show that text plus voice beats either one alone, but they are offline scripts that fail when audio is missing.

## V1 scope decisions (finalized 2026-12-05)
- **English only** (D-29).
- **Validated questionnaires:** PHQ-8 (depression, 0 to 24), GAD-7 (anxiety, 0 to 21) and PC-PTSD-5 (PTSD, 0 to 5), plus a separate safety question (D-32, D-34).
- **ML estimates** from text and voice for **Depression and PTSD only**. There is no anxiety model (D-27).
- Questionnaire scores and ML estimates are shown **separately** and never combined (D-34).
- ML is **Inconclusive when there is not enough text**; the minimum length is set by validation (D-35).
- The check-in has **7 wellbeing prompts** (frequency answer, optional text, voice); they are not clinically scored (D-31).
- **Asynchronous processing** with FastAPI, Celery, Redis, Celery Beat and PostgreSQL (D-30, D-36).
- **Datasets:** DAIC-WOZ only, after access is confirmed (D-28). EATD-Corpus is excluded (D-33).
- **Voluntary sections:** questionnaires can be skipped (no score if partial). The safety question is optional, and unanswered gives Unknown (D-38, D-40).
- **Counselor notifications:** in-app only, with consent (sharing on, active counselor). Crisis guidance is always on screen (D-43).
- **Audio:** per-file encryption and cryptographic erasure within 24 h (D-42).
- **Future, not V1:** PCL-5 counselor-level assessment.

## Solution in one line
A browser check-in (voice or typed) is analyzed through text and audio, fused and calibrated, explained in plain language and tracked over time. It is shared with a verified counselor only with consent.

## Objectives
1. Give adults an easy check-in with 5 to 10 questions, answered by voice or by typing, with a switch to typing at any time.
2. Analyze the words (Whisper speech-to-text, DistilBERT text model, crisis-word list) and the voice (16 kHz audio, VAD, eGeMAPS and other voice features).
3. Fuse the text and audio scores, fall back to text only when the audio is unusable, apply Platt calibration and mark weak results as Inconclusive.
4. Show the risk level for each condition with the top 3 reasons (SHAP) in plain language.
5. Track results over time and offer a PDF summary.
6. Protect privacy and safety:
   - 18+ only, with non-diagnostic notices and helplines;
   - audio deleted within 24 hours;
   - counselor access only with consent.
7. Give counselors a review dashboard. Give admins account control with no access to screening data.

## Users (actors)
| Actor | Type | What they do |
|---|---|---|
| Participant | Primary (most important) | Registers, gives consent, links a counselor, does check-ins, views reports and trends, downloads PDFs, deletes account |
| Counselor | Primary | Registers for approval (license number and institution), reviews shared cases and alerts, marks alerts reviewed, adds private notes |
| Admin | Primary | Approves or rejects counselors, activates or deactivates users; **no access to screening data** |
| System | Secondary (internal) | Runs the multimodal screening after submission; deletes expired audio |

## Scope (in SRDS v2)
Product scope is defined only by the users and their tasks. There is no in-scope/out-of-scope table (the team removed it on 2026-12-04).

## Six modules (from the approved proposal) and ownership
| Module | Title | Owner |
|---|---|---|
| Mod-I | Text Intelligence (Whisper STT, text cleaning, NLP model, crisis-word check, text risk scores) | Saad Zaffar Laghari |
| Mod-II | Audio Intelligence (16 kHz mono WAV, VAD, quality check, pitch/pauses/jitter/shimmer/MFCC/eGeMAPS, audio risk scores) | Muneeb Shoaib Bajwa |
| Mod-III | Multimodal Fusion (weighted fusion, single-input fallback, Platt calibration, confidence, risk levels) | Joint (Muneeb and Saad) |
| Mod-IV | Backend, Database and Authentication (FastAPI, JWT, roles, consent and sharing checks, PostgreSQL, PDFs, 24 h audio deletion) | Saad Zaffar Laghari |
| Mod-V | Frontend and Visualization (React 18 and Tailwind portal, check-in UI, result cards, Recharts trends, Counselor and Admin pages) | Muneeb Shoaib Bajwa |
| Mod-VI | Explainability and Longitudinal Monitoring (SHAP top 3 factors, plain-language phrases, moving averages, notable changes) | Joint (Muneeb and Saad) |

## Application areas
University counseling offices, workplace wellbeing programs, community mental health services, individuals tracking their own wellbeing, and research or teaching in speech, NLP and explainable AI.

## Datasets and key references
- **Datasets:**
  - DAIC-WOZ (Gratch et al., 2014): English clinical interviews, with depression (PHQ-8) and PTSD (PCL-C) labels. Access requires a signed agreement.
  - EATD-Corpus (Shen et al., 2022): Chinese, audio and text, depression labels. **Excluded from V1 training and validation (D-33)**; it may be kept only as a future cross-lingual research reference.
  - Access to both datasets must be confirmed before training (D-28).
- **Validated instruments used in V1:** PHQ-8 and GAD-7 (Kroenke, Spitzer, Williams and colleagues; public domain, no permission required to reproduce, display or distribute), and PC-PTSD-5 (Prins et al., 2016, VA National Center for PTSD; public domain according to the VA, used with attribution and a stated cut-off limitation, D-41). PCL-5 is for the future only.
- **Models and methods:** Whisper (Radford et al., 2023), DistilBERT (Sanh et al., 2019), eGeMAPS (Eyben et al., 2016), Platt scaling (Platt, 1999), SHAP (Lundberg and Lee, 2017).
- **Clinical scales used as the basis for the conditions:** PHQ-9 (Kroenke et al., 2001), GAD-7 (Spitzer et al., 2006), PCL-5 (Blevins et al., 2015).
- **Speech and mental health review:** Cummins et al., 2015.
