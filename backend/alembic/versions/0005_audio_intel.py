"""Phase 5 (pre-G1): audio quality, speech seconds, validity and features per recording (D-54).

Columns only; no new table (the model stays at 7 tables). No audio is stored, only numbers.

Revision ID: 0005
Revises: 0004
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("responses", sa.Column("audio_quality", sa.REAL(), nullable=True))
    op.add_column("responses", sa.Column("audio_speech_s", sa.REAL(), nullable=True))
    op.add_column("responses", sa.Column("audio_valid", sa.Boolean(), nullable=True))
    op.add_column("responses", sa.Column("audio_features", postgresql.JSONB(), nullable=True))
    op.create_check_constraint(
        "audio_quality_range", "responses", "audio_quality IS NULL OR (audio_quality >= 0 AND audio_quality <= 1)"
    )
    op.create_check_constraint("audio_speech_nonneg", "responses", "audio_speech_s IS NULL OR audio_speech_s >= 0")
    op.create_check_constraint(
        "audio_features_need_valid", "responses", "audio_features IS NULL OR audio_valid IS TRUE"
    )


def downgrade() -> None:
    for name in ("audio_features_need_valid", "audio_speech_nonneg", "audio_quality_range"):
        op.drop_constraint(op.f(f"ck_responses_{name}"), "responses", type_="check")
    for col in ("audio_features", "audio_valid", "audio_speech_s", "audio_quality"):
        op.drop_column("responses", col)
