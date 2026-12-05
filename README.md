# MindSense

A multimodal (text and speech) mental health **screening** web app for adults. FYP, COMSATS University Islamabad,
Wah Campus, session 2023-2027. Team: Muneeb Shoaib Bajwa (FA23-BCS-080), Saad Zaffar Laghari (FA23-BCS-169).
Supervisor: Ms. Samra Siddiqui.

MindSense provides preliminary screening only. It is not a medical diagnosis and is not monitored in real time.

**AI tools and new team members: read `AGENTS.md` first.** It holds the status, the hard rules and the file map.

## How the pieces fit together

```
Browser (React)  ──HTTP──▶  api (FastAPI)  ──SQL──▶  db (PostgreSQL)
                                │                        ▲
                                │ "process session X"    │ results, job status
                                ▼                        │
                            redis (queue) ──▶ worker (Celery: Whisper + ML) 
                                               ▲
                            beat ──hourly──────┘ (audio cleanup)
```

- **api** answers the browser quickly. For a check-in it saves the answers, puts a small job message on the queue and
  returns `202 Accepted` at once.
- **worker** takes the job, does the slow work (transcription, models, scoring) and writes the result to PostgreSQL.
- **PostgreSQL** keeps everything permanent, including each job's status. Redis only carries job messages.
- **beat** is a clock that starts the hourly audio cleanup.
- Audio is encrypted per file. Keys live only in RAM, so destroying a key makes that recording unrecoverable (D-45).

## Repository layout

| Path | Contents |
|---|---|
| `backend/app/core/` | Settings (from environment variables), database connection, password hashing |
| `backend/app/models/` | The 7 database tables as SQLAlchemy models, with the allowed values in `enums.py` |
| `backend/app/seed/` | Item wording (`instruments.py`) and the first-admin script |
| `backend/app/worker/` | Celery app and tasks |
| `backend/alembic/versions/` | Database migrations: `0001` creates the tables, `0002` seeds the 29 items |
| `backend/tests/` | Tests (run against a real PostgreSQL) |
| `frontend/` | React + TypeScript app (placeholder in Phase 1) |
| `ml/` | Model training and validation (from Phase 4; blocked on dataset access) |
| `docs/` | Project memory, design files, SRDS and mock-ups |

## Run it with Docker

```bash
cp .env.example .env              # then edit the passwords
./scripts/make_secrets.sh         # creates secrets/audio_kek and secrets/admin_password
docker compose up --build
```

- API health check: http://localhost:8000/api/v1/health
- Web app: http://localhost:5173
- The api container applies migrations and creates the first admin on start-up.
- Host requirement for real deployments: swap disabled or encrypted (D-45). Exclude the `audio_store` and
  `audio_keys` volumes from all backups.

## Run the backend tests without Docker

You need Python 3.11+ and a PostgreSQL 14+ database you can drop and recreate (the tests wipe it).

```bash
cd backend
pip install -e ".[dev]"
export TEST_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/mindsense_test"
ruff check . && ruff format --check .
pytest -q
```

## Working rules (short version)

- English only. Non-diagnostic wording everywhere. Never "Student" or "Professional".
- Never combine questionnaire scores with AI estimates. Inconclusive, Unknown, Skipped and Incomplete are never shown as Low or safe.
- Counselor notifications are in-app only, and only when sharing is on. Never bypass `sharing_enabled`.
- Do not commit `.env`, anything in `secrets/`, datasets, audio or model weights.
- Every decision goes in `docs/context/04_DECISION_LOG.md`; every session ends with an entry in `docs/context/SESSION_LOG.md`.
