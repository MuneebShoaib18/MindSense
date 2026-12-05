"""The database structure: migrations apply cleanly, match the models, and keep D-45's rule."""

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect

from app.models import Base
from tests.conftest import alembic_config

EXPECTED_TABLES = {
    "users",
    "consents",
    "questions",
    "checkin_sessions",
    "responses",
    "screening_results",
    "explanation_factors",
}


def test_exactly_seven_tables(engine):
    tables = set(inspect(engine).get_table_names()) - {"alembic_version"}
    assert tables == EXPECTED_TABLES  # AGENTS.md rule 7: 7 tables in V1


def test_models_match_migrations(engine):
    """If someone edits a model but forgets a migration, this fails."""
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata)
    assert diff == []


def test_no_encryption_key_stored_in_database(engine):
    """D-45: audio keys live only in the RAM keystore, never in PostgreSQL (backups would keep them)."""
    for table in EXPECTED_TABLES:
        for col in inspect(engine).get_columns(table):
            assert "key" not in col["name"].lower(), f"{table}.{col['name']} looks like a key column"


def test_downgrade_and_upgrade_again(engine):
    cfg = alembic_config()
    command.downgrade(cfg, "base")
    assert set(inspect(engine).get_table_names()) - {"alembic_version"} == set()
    command.upgrade(cfg, "head")
    assert set(inspect(engine).get_table_names()) - {"alembic_version"} == EXPECTED_TABLES
