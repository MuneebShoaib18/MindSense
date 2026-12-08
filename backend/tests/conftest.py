"""Test setup.

Tests use a real PostgreSQL database (set TEST_DATABASE_URL), because the safety rules live in
PostgreSQL CHECK constraints and only a real database can prove they work. Each test session
wipes the schema and runs every Alembic migration from scratch.
"""

import os
import uuid

import pytest

TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://postgres@localhost:5432/mindsense_test")
os.environ["DATABASE_URL"] = TEST_DB  # must be set before app modules are imported
os.environ.setdefault("JWT_SECRET", "test-only-signing-key-0123456789abcdef")

# Audio: a throwaway KEK and store, so encryption runs for real in tests (D-42, D-45).
import base64  # noqa: E402
import tempfile  # noqa: E402

_AUDIO = tempfile.mkdtemp(prefix="mindsense-audio-")
with open(os.path.join(_AUDIO, "kek"), "w") as _f:
    _f.write(base64.b64encode(os.urandom(32)).decode())
os.environ["AUDIO_KEK_FILE"] = os.path.join(_AUDIO, "kek")
os.environ["AUDIO_STORE_DIR"] = os.path.join(_AUDIO, "store")
os.environ["AUDIO_KEYS_DIR"] = os.path.join(_AUDIO, "keys")
# The real Whisper model is never loaded in tests; tests that need speech to text install a stand-in.
os.environ["STT_ENABLED"] = "false"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

BACKEND_DIR = os.path.dirname(os.path.dirname(__file__))


def alembic_config() -> Config:
    cfg = Config(os.path.join(BACKEND_DIR, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BACKEND_DIR, "alembic"))
    return cfg


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(TEST_DB)
    with eng.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    command.upgrade(alembic_config(), "head")
    from app.worker.celery_app import celery_app

    celery_app.conf.task_always_eager = True  # submit runs the screening job inline in tests
    yield eng
    eng.dispose()


@pytest.fixture
def client(engine):
    """API test client. API calls commit, so account tables are emptied after each test."""
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c
    with engine.begin() as connection:  # users cascade to consents, sessions, responses, results
        connection.execute(text("TRUNCATE users CASCADE"))


@pytest.fixture
def conn(engine):
    """A connection inside a transaction that is rolled back after each test, so tests never affect each other."""
    connection = engine.connect()
    trans = connection.begin()
    yield connection
    trans.rollback()
    connection.close()


# Helpers that insert minimal valid rows, so each test only states what it is testing.


def make_user(conn, role="PARTICIPANT", status="ACTIVE") -> uuid.UUID:
    return conn.execute(
        text(
            "INSERT INTO users (full_name, email, password_hash, role, status) "
            "VALUES ('Test', :e, 'x', :r, :s) RETURNING id"
        ),
        {"e": f"{uuid.uuid4()}@example.org", "r": role, "s": status},
    ).scalar_one()


def make_session(conn, participant_id) -> uuid.UUID:
    return conn.execute(
        text(
            "INSERT INTO checkin_sessions (participant_id, input_mode, status) "
            "VALUES (:p, 'TEXT', 'PROCESSING') RETURNING id"
        ),
        {"p": participant_id},
    ).scalar_one()


VALID_RESULT = dict(
    phq8_status="SCORED",
    phq8_total=12,
    phq8_category="MODERATE",
    phq8_positive=True,
    gad7_status="SKIPPED",
    gad7_total=None,
    gad7_category=None,
    gad7_positive=None,
    pcptsd5_status="SCORED",
    pcptsd5_trauma_exposure=False,
    pcptsd5_total=0,
    pcptsd5_positive=False,
    pcptsd5_cutoff_used=4,
    safety_response="UNANSWERED",
    safety_status="UNKNOWN",
    ml_depression_level="INCONCLUSIVE",
    ml_depression_reason="INSUFFICIENT_TEXT",
    ml_ptsd_level="INCONCLUSIVE",
    ml_ptsd_reason="INSUFFICIENT_TEXT",
    text_source="NONE",
    model_version="test",
    alert_reasons=["PHQ8_POSITIVE"],
    alert_status="PENDING",
    notification_status="NOT_SENT",
    notification_reason="SHARING_OFF",
    notified_counselor_id=None,
)


def insert_result(conn, session_id, **overrides) -> uuid.UUID:
    row = {**VALID_RESULT, **overrides, "session_id": session_id}
    cols = ", ".join(row)
    vals = ", ".join(f":{k}" for k in row)
    return conn.execute(text(f"INSERT INTO screening_results ({cols}) VALUES ({vals}) RETURNING id"), row).scalar_one()
