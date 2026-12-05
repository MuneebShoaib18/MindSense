"""Seed the item bank: 7 wellbeing prompts, PHQ-8, GAD-7, PC-PTSD-5 (exposure + 5 items) and the
safety question. 29 rows in total.

This is a "data migration": it changes rows, not structure. Questions are seeded by migration
(not by hand) so every environment shows identical, verified wording.

The admin account is NOT created here. Migrations run everywhere, including throwaway test
databases, so a real account with a password does not belong in them. Use
`python -m app.seed.create_admin` instead (reads the password from a Docker secret).

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.seed.instruments import all_question_rows

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

questions = sa.table(
    "questions",
    sa.column("instrument", sa.Text),
    sa.column("item_code", sa.Text),
    sa.column("answer_type", sa.Text),
    sa.column("allows_text", sa.Boolean),
    sa.column("allows_voice", sa.Boolean),
    sa.column("domain", sa.Text),
    sa.column("prompt_text", sa.Text),
    sa.column("display_order", sa.Integer),
)


def upgrade() -> None:
    # NOTE: wording comes from app/seed/instruments.py. If wording ever has to change after release,
    # add a NEW migration that updates the rows; never edit this one (history must stay reproducible).
    op.bulk_insert(questions, all_question_rows())


def downgrade() -> None:
    op.execute("DELETE FROM questions")
