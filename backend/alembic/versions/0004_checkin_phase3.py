"""Phase 3: skipped sections, MODEL_UNAVAILABLE reason, QUEUE_UNAVAILABLE error (D-51).

Columns and allowed values only; no new table (the model stays at 7 tables).

Revision ID: 0004
Revises: 0003
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_REASONS = "'INSUFFICIENT_TEXT', 'LOW_CONFIDENCE'"
NEW_REASONS = "'INSUFFICIENT_TEXT', 'LOW_CONFIDENCE', 'MODEL_UNAVAILABLE'"
OLD_ERRORS = "'MODEL_ERROR', 'TIMEOUT', 'STORAGE_ERROR', 'AUDIO_KEY_LOST'"
NEW_ERRORS = "'MODEL_ERROR', 'TIMEOUT', 'STORAGE_ERROR', 'AUDIO_KEY_LOST', 'QUEUE_UNAVAILABLE'"


def _reasons(values: str) -> None:
    for cond in ("depression", "ptsd"):
        name = f"ml_{cond}_reason_valid"
        op.drop_constraint(op.f(f"ck_screening_results_{name}"), "screening_results", type_="check")
        op.create_check_constraint(
            name, "screening_results", f"ml_{cond}_reason IS NULL OR ml_{cond}_reason IN ({values})"
        )


def _errors(values: str) -> None:
    op.drop_constraint(op.f("ck_checkin_sessions_error_code_valid"), "checkin_sessions", type_="check")
    op.create_check_constraint(
        "error_code_valid", "checkin_sessions", f"error_code IS NULL OR error_code IN ({values})"
    )


def upgrade() -> None:
    op.add_column(
        "checkin_sessions",
        sa.Column("skipped_sections", postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
    )
    _reasons(NEW_REASONS)
    _errors(NEW_ERRORS)


def downgrade() -> None:
    _errors(OLD_ERRORS)
    _reasons(OLD_REASONS)
    op.drop_column("checkin_sessions", "skipped_sections")
