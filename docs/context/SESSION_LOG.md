# Session Log

Append one entry per work session (newest at the bottom). Keep each entry short.

Template:
```
## YYYY-MM-DD · <who / which AI tool>
- Worked on: <SFR/UC IDs, module>
- Done: <what was completed>
- Decisions: <D-xx added, or "none">
- Next: <the next concrete step>
- Blockers: <none / description>
```

---

## 2026-12-04 · SRDS revision 1
- Worked on: the whole SRDS
- Done: applied 11 review changes (Participant/Counselor naming, user-perspective FRs, new class diagram and ERD, removed deployment and conventions)
- Decisions: D-08 to D-18
- Next: format alignment

## 2026-12-05 · SRDS v2 and memory pack
- Worked on: SRDS format (Craftra AI template), all diagrams, 5 new UI screens, this memory pack
- Done: SRDS v2 (56 pages); `AGENTS.md` and `docs/context/` created
- Decisions: D-19 to D-26
- Next: Phase 1 (repository, Docker Compose, Alembic schema for 7 tables, seed question bank); resolve Q1 to Q4 early
- Blockers: Q3 (DAIC-WOZ access status unknown)

## 2026-12-05 · Pre-development decisions (project owner)
- Worked on: scope and architecture decisions before development
- Done: recorded D-27 (Anxiety via GAD-7, no anxiety model in V1), D-28 (dataset access gate), D-29 (English only), D-30 (asynchronous screening), D-31 (7 wellbeing prompts with frequency answers, optional text and voice; not clinically scored)
- Decisions: D-27 to D-31; new open questions Q15 to Q19
- Next: Phase 1 setup; choose the job queue library (Q4); submit the dataset application(s); approve the schema additions (03 §5.1); confirm the GAD-7 level mapping (Q17); SRDS v2.1 update
- Blockers: model training blocked until Gate G1 (dataset access)

## 2026-12-05 (evening) · Finalized V1 decisions and design update
- Worked on: scope, questionnaires, ML rules, async architecture, schema, API, frontend states
- Done:
  - D-32 (GAD-7 categories), D-33 (EATD excluded), D-34 (PHQ-8, GAD-7, PC-PTSD-5, safety question, separate display), D-35 (Inconclusive on insufficient text), D-36 (Celery + Redis + Beat), D-37 (docs updated);
  - rewrote 03; added `docs/design/schema_v1.sql`, `api_contract_v1.md` and `frontend_result_states.md`;
  - updated 01, 02 (SFR changes, SFR-027 to SFR-033), 05, 06 and 07.
- Decisions: D-32 to D-37; resolved Q4, Q15, Q16, Q17, Q18; new Q20 to Q24
- Next: confirm Q20 to Q24; Phase 1 setup; submit the dataset application; SRDS v2.1 update
- Blockers: model training blocked until Gate G1

## 2026-12-05 (night) · Q20 to Q24 confirmed
- Worked on: questionnaire completion, safety question, PC-PTSD-5, audio erasure, counselor notifications
- Done:
  - D-38 to D-43;
  - updated the schema (per-questionnaire status and positive flags, safety status, notification columns), the API contract (skip endpoint, safety values, notifications, escalation policy), the frontend states (safety screen, transparency lines, counselor notifications), 03 §6 and §8.2 to §8.3, the security requirements, and SFR-034 and SFR-035.
- Decisions: D-38 to D-43; resolved Q20 to Q24
- Next: Phase 1 setup; submit the dataset application; SRDS v2.1 update
- Blockers: model training blocked until Gate G1

## 2026-12-05 (late night) · Pre-Phase-1 checks and Phase 1
- Worked on: the three pre-Phase-1 checks (notification withdrawal, audio erasure, emergency wording), then Phase 1.
- Done:
  - D-44 (withdraw unseen notifications, never resend), D-45 (RAM keystore, read-only containers, tmpfs scratch, no backups of audio or keys), D-46 (required "not monitored in real time" sentence, banned phrases); docs updated accordingly. Counselor notifications confirmed in-app only (no email or SMS).
  - Phase 1 code: `backend/` (FastAPI health endpoint, config, DB session, Argon2id hashing, 7 SQLAlchemy models with CHECK constraints, Alembic `0001` and `0002`, admin bootstrap, Celery app with `system.ping` and the hourly `cleanup.delete_expired_audio` stub), `frontend/` placeholder, `ml/` README, `docker-compose.yml`, `.env.example`, `scripts/make_secrets.sh`, CI workflow.
  - Verified PHQ-8, GAD-7 and PC-PTSD-5 wording against published sources (`docs/design/instrument_sources.md`).
  - 40 tests pass on PostgreSQL 16 (migrations, models match migrations, no key column, seed counts and wording, 20+ constraint tests, health, worker, Celery settings, Argon2id, safety texts). A real Celery worker and Beat ran against Redis.
- Decisions: D-47 (implementation choices)
- Next: run `docker compose up` on a team machine; Phase 2 (accounts, consent, sharing); submit the dataset application; SRDS v2.1 update
- Blockers: model training blocked until Gate G1; Docker not yet tried on a real host


## 2026-12-08
- Restyled the 5 HTML UI mock-ups with a new theme and much less text (D-48); PNGs regenerated.
- Fixed the dashboard mock-up: it showed an ML anxiety estimate and mixed sections; now AI estimates and questionnaires are separate.
- Built the D-48 theme into `frontend/`: hash-routed preview screens (login, signup, dashboard, privacy, admin) with sample data in `src/demoData.ts`; safety text still comes from `safetyText.ts`. Not connected to the API yet (Phases 2 and 4).
- Preview login now shows the user's own name (localStorage preview session, no passwords stored); every button now acts or explains what is coming; added log out, delete confirm, invite-code check, admin role guard.
