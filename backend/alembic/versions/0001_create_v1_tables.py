"""Create the 7 MindSense V1 tables (users, consents, questions, checkin_sessions, responses,
screening_results, explanation_factors) with their CHECK constraints and indexes.

Generated from app/models with `alembic revision --autogenerate`, then reviewed by hand.
Matches docs/design/schema_v1.sql (D-27 to D-46).

Revision ID: 0001
Revises:
Create Date: 2026-12-05 23:08:39.678576

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "questions",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("instrument", sa.Text(), nullable=False),
        sa.Column("item_code", sa.Text(), nullable=False),
        sa.Column("answer_type", sa.Text(), nullable=False),
        sa.Column("allows_text", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("allows_voice", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("domain", sa.Text(), nullable=True),
        sa.Column("prompt_text", sa.Text(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.CheckConstraint(
            "answer_type IN ('FREQUENCY_5', 'FREQUENCY_4', 'YES_NO', 'YES_NO_DECLINE')",
            name=op.f("ck_questions_answer_type_valid"),
        ),
        sa.CheckConstraint(
            "instrument IN ('WELLBEING', 'PHQ8', 'GAD7', 'PCPTSD5', 'SAFETY')",
            name=op.f("ck_questions_instrument_valid"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_questions")),
        sa.UniqueConstraint("item_code", name=op.f("uq_questions_item_code")),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("license_no", sa.Text(), nullable=True),
        sa.Column("institution", sa.Text(), nullable=True),
        sa.Column("invite_code", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("role IN ('PARTICIPANT', 'COUNSELOR', 'ADMIN')", name=op.f("ck_users_role_valid")),
        sa.CheckConstraint("status IN ('ACTIVE', 'PENDING', 'DEACTIVATED')", name=op.f("ck_users_status_valid")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
        sa.UniqueConstraint("invite_code", name=op.f("uq_users_invite_code")),
    )
    op.create_table(
        "checkin_sessions",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("participant_id", sa.UUID(), nullable=False),
        sa.Column("input_mode", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("task_id", sa.Text(), nullable=True),
        sa.Column("attempts", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("error_code", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "error_code IS NULL OR error_code IN ('MODEL_ERROR', 'TIMEOUT', 'STORAGE_ERROR', 'AUDIO_KEY_LOST')",
            name=op.f("ck_checkin_sessions_error_code_valid"),
        ),
        sa.CheckConstraint("input_mode IN ('VOICE', 'TEXT')", name=op.f("ck_checkin_sessions_input_mode_valid")),
        sa.CheckConstraint(
            "status IN ('IN_PROGRESS', 'SUBMITTED', 'PROCESSING', 'COMPLETED', 'FAILED', 'CANCELLED')",
            name=op.f("ck_checkin_sessions_status_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["participant_id"], ["users.id"], name=op.f("fk_checkin_sessions_participant_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_checkin_sessions")),
    )
    op.create_index(
        "ix_sessions_participant",
        "checkin_sessions",
        ["participant_id", sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_table(
        "consents",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("participant_id", sa.UUID(), nullable=False),
        sa.Column("counselor_id", sa.UUID(), nullable=True),
        sa.Column("policy_version", sa.Text(), nullable=False),
        sa.Column("is_granted", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("sharing_enabled", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["counselor_id"], ["users.id"], name=op.f("fk_consents_counselor_id_users"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["participant_id"], ["users.id"], name=op.f("fk_consents_participant_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_consents")),
        sa.UniqueConstraint("participant_id", name=op.f("uq_consents_participant_id")),
    )
    op.create_table(
        "responses",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("session_id", sa.UUID(), nullable=False),
        sa.Column("question_id", sa.UUID(), nullable=False),
        sa.Column("answer_value", sa.SmallInteger(), nullable=True),
        sa.Column("answer_text", sa.Text(), nullable=True),
        sa.Column("transcript_text", sa.Text(), nullable=True),
        sa.Column("audio_path", sa.Text(), nullable=True),
        sa.Column("audio_duration_s", sa.REAL(), nullable=True),
        sa.Column("audio_deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"], name=op.f("fk_responses_question_id_questions")),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["checkin_sessions.id"],
            name=op.f("fk_responses_session_id_checkin_sessions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_responses")),
        sa.UniqueConstraint("session_id", "question_id", name="uq_responses_session_question"),
    )
    op.create_index(
        "ix_responses_audio_pending",
        "responses",
        ["created_at"],
        unique=False,
        postgresql_where=sa.text("audio_path IS NOT NULL"),
    )
    op.create_table(
        "screening_results",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("session_id", sa.UUID(), nullable=False),
        sa.Column("phq8_status", sa.Text(), nullable=False),
        sa.Column("phq8_total", sa.SmallInteger(), nullable=True),
        sa.Column("phq8_category", sa.Text(), nullable=True),
        sa.Column("phq8_positive", sa.Boolean(), nullable=True),
        sa.Column("gad7_status", sa.Text(), nullable=False),
        sa.Column("gad7_total", sa.SmallInteger(), nullable=True),
        sa.Column("gad7_category", sa.Text(), nullable=True),
        sa.Column("gad7_positive", sa.Boolean(), nullable=True),
        sa.Column("pcptsd5_status", sa.Text(), nullable=False),
        sa.Column("pcptsd5_trauma_exposure", sa.Boolean(), nullable=True),
        sa.Column("pcptsd5_total", sa.SmallInteger(), nullable=True),
        sa.Column("pcptsd5_positive", sa.Boolean(), nullable=True),
        sa.Column("pcptsd5_cutoff_used", sa.SmallInteger(), nullable=True),
        sa.Column("safety_response", sa.Text(), nullable=False),
        sa.Column("safety_status", sa.Text(), nullable=False),
        sa.Column("ml_depression_level", sa.Text(), nullable=False),
        sa.Column("ml_depression_confidence", sa.Text(), nullable=True),
        sa.Column("ml_depression_prob", sa.REAL(), nullable=True),
        sa.Column("ml_depression_reason", sa.Text(), nullable=True),
        sa.Column("ml_ptsd_level", sa.Text(), nullable=False),
        sa.Column("ml_ptsd_confidence", sa.Text(), nullable=True),
        sa.Column("ml_ptsd_prob", sa.REAL(), nullable=True),
        sa.Column("ml_ptsd_reason", sa.Text(), nullable=True),
        sa.Column("text_source", sa.Text(), nullable=False),
        sa.Column("audio_used", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("model_version", sa.Text(), nullable=False),
        sa.Column("crisis_language_flag", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("alert_reasons", postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
        sa.Column("alert_status", sa.Text(), nullable=False),
        sa.Column("notification_status", sa.Text(), nullable=False),
        sa.Column("notification_reason", sa.Text(), nullable=True),
        sa.Column("notified_counselor_id", sa.UUID(), nullable=True),
        sa.Column("notification_created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notification_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notification_access_revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("counselor_note", sa.Text(), nullable=True),
        sa.Column("reviewed_by", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "(gad7_status = 'SCORED' AND gad7_total IS NOT NULL AND gad7_positive IS NOT NULL AND gad7_category IS NOT NULL) OR (gad7_status <> 'SCORED' AND gad7_total IS NULL AND gad7_positive IS NULL AND gad7_category IS NULL)",
            name=op.f("ck_screening_results_gad7_score_only_when_scored"),
        ),
        sa.CheckConstraint(
            "(ml_depression_level = 'INCONCLUSIVE') = (ml_depression_reason IS NOT NULL)",
            name=op.f("ck_screening_results_ml_depression_reason_only_if_inconclusive"),
        ),
        sa.CheckConstraint(
            "(ml_ptsd_level = 'INCONCLUSIVE') = (ml_ptsd_reason IS NOT NULL)",
            name=op.f("ck_screening_results_ml_ptsd_reason_only_if_inconclusive"),
        ),
        sa.CheckConstraint(
            "(notification_status = 'NOT_SENT') = (notification_reason IS NOT NULL) OR notification_status = 'UNDELIVERABLE'",
            name=op.f("ck_screening_results_notification_reason_consistent"),
        ),
        sa.CheckConstraint(
            "(pcptsd5_status = 'SCORED' AND pcptsd5_total IS NOT NULL AND pcptsd5_positive IS NOT NULL) OR (pcptsd5_status <> 'SCORED' AND pcptsd5_total IS NULL AND pcptsd5_positive IS NULL)",
            name=op.f("ck_screening_results_pcptsd5_score_only_when_scored"),
        ),
        sa.CheckConstraint(
            "(phq8_status = 'SCORED' AND phq8_total IS NOT NULL AND phq8_positive IS NOT NULL AND phq8_category IS NOT NULL) OR (phq8_status <> 'SCORED' AND phq8_total IS NULL AND phq8_positive IS NULL AND phq8_category IS NULL)",
            name=op.f("ck_screening_results_phq8_score_only_when_scored"),
        ),
        sa.CheckConstraint(
            "(safety_response = 'YES' AND safety_status = 'YES_REPORTED') OR (safety_response = 'NO' AND safety_status = 'NO_REPORTED') OR (safety_response IN ('PREFER_NOT_TO_ANSWER', 'UNANSWERED') AND safety_status = 'UNKNOWN')",
            name=op.f("ck_screening_results_safety_status_matches_response"),
        ),
        sa.CheckConstraint(
            "alert_reasons <@ ARRAY['SAFETY_QUESTION_YES', 'CRISIS_LANGUAGE', 'PHQ8_POSITIVE', 'GAD7_POSITIVE', 'PCPTSD5_POSITIVE', 'ML_HIGH_DEPRESSION', 'ML_HIGH_PTSD']::text[]",
            name=op.f("ck_screening_results_alert_reasons_valid"),
        ),
        sa.CheckConstraint(
            "alert_status IN ('NONE', 'PENDING', 'REVIEWED')", name=op.f("ck_screening_results_alert_status_valid")
        ),
        sa.CheckConstraint(
            "gad7_category IS NULL OR gad7_category IN ('MINIMAL', 'MILD', 'MODERATE', 'SEVERE')",
            name=op.f("ck_screening_results_gad7_category_valid"),
        ),
        sa.CheckConstraint(
            "gad7_status IN ('SCORED', 'SKIPPED', 'INCOMPLETE')", name=op.f("ck_screening_results_gad7_status_valid")
        ),
        sa.CheckConstraint(
            "ml_depression_confidence IS NULL OR ml_depression_confidence IN ('HIGH', 'LOW')",
            name=op.f("ck_screening_results_ml_depression_confidence_valid"),
        ),
        sa.CheckConstraint(
            "ml_depression_level IN ('LOW', 'MODERATE', 'HIGH', 'INCONCLUSIVE')",
            name=op.f("ck_screening_results_ml_depression_level_valid"),
        ),
        sa.CheckConstraint(
            "ml_depression_reason IS NULL OR ml_depression_reason IN ('INSUFFICIENT_TEXT', 'LOW_CONFIDENCE')",
            name=op.f("ck_screening_results_ml_depression_reason_valid"),
        ),
        sa.CheckConstraint(
            "ml_ptsd_confidence IS NULL OR ml_ptsd_confidence IN ('HIGH', 'LOW')",
            name=op.f("ck_screening_results_ml_ptsd_confidence_valid"),
        ),
        sa.CheckConstraint(
            "ml_ptsd_level IN ('LOW', 'MODERATE', 'HIGH', 'INCONCLUSIVE')",
            name=op.f("ck_screening_results_ml_ptsd_level_valid"),
        ),
        sa.CheckConstraint(
            "ml_ptsd_reason IS NULL OR ml_ptsd_reason IN ('INSUFFICIENT_TEXT', 'LOW_CONFIDENCE')",
            name=op.f("ck_screening_results_ml_ptsd_reason_valid"),
        ),
        sa.CheckConstraint(
            "notification_reason IS NULL OR notification_reason IN ('SHARING_OFF', 'NO_COUNSELOR_LINKED', 'COUNSELOR_UNAVAILABLE')",
            name=op.f("ck_screening_results_notification_reason_valid"),
        ),
        sa.CheckConstraint(
            "notification_status IN ('NOT_REQUIRED', 'NOT_SENT', 'AWAITING_COUNSELOR', 'SEEN', 'REVIEWED', 'WITHDRAWN', 'UNDELIVERABLE')",
            name=op.f("ck_screening_results_notification_status_valid"),
        ),
        sa.CheckConstraint(
            "pcptsd5_status <> 'SCORED' OR pcptsd5_cutoff_used IS NOT NULL",
            name=op.f("ck_screening_results_pcptsd5_cutoff_recorded"),
        ),
        sa.CheckConstraint(
            "pcptsd5_status IN ('SCORED', 'SKIPPED', 'INCOMPLETE')",
            name=op.f("ck_screening_results_pcptsd5_status_valid"),
        ),
        sa.CheckConstraint(
            "phq8_category IS NULL OR phq8_category IN ('MINIMAL', 'MILD', 'MODERATE', 'MODERATELY_SEVERE', 'SEVERE')",
            name=op.f("ck_screening_results_phq8_category_valid"),
        ),
        sa.CheckConstraint(
            "phq8_status IN ('SCORED', 'SKIPPED', 'INCOMPLETE')", name=op.f("ck_screening_results_phq8_status_valid")
        ),
        sa.CheckConstraint(
            "safety_response IN ('NO', 'YES', 'PREFER_NOT_TO_ANSWER', 'UNANSWERED')",
            name=op.f("ck_screening_results_safety_response_valid"),
        ),
        sa.CheckConstraint(
            "safety_status IN ('NO_REPORTED', 'YES_REPORTED', 'UNKNOWN')",
            name=op.f("ck_screening_results_safety_status_valid"),
        ),
        sa.CheckConstraint(
            "text_source IN ('TYPED', 'TRANSCRIPT', 'BOTH', 'NONE')",
            name=op.f("ck_screening_results_text_source_valid"),
        ),
        sa.CheckConstraint("gad7_total BETWEEN 0 AND 21", name=op.f("ck_screening_results_gad7_total_range")),
        sa.CheckConstraint("pcptsd5_total BETWEEN 0 AND 5", name=op.f("ck_screening_results_pcptsd5_total_range")),
        sa.CheckConstraint(
            "pcptsd5_trauma_exposure IS DISTINCT FROM FALSE OR pcptsd5_total = 0",
            name=op.f("ck_screening_results_pcptsd5_no_exposure_scores_zero"),
        ),
        sa.CheckConstraint("phq8_total BETWEEN 0 AND 24", name=op.f("ck_screening_results_phq8_total_range")),
        sa.ForeignKeyConstraint(
            ["notified_counselor_id"],
            ["users.id"],
            name=op.f("fk_screening_results_notified_counselor_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by"], ["users.id"], name=op.f("fk_screening_results_reviewed_by_users"), ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["checkin_sessions.id"],
            name=op.f("fk_screening_results_session_id_checkin_sessions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_screening_results")),
        sa.UniqueConstraint("session_id", name=op.f("uq_screening_results_session_id")),
    )
    op.create_index(
        "ix_results_counselor_notifications",
        "screening_results",
        ["notified_counselor_id", "notification_status"],
        unique=False,
    )
    op.create_table(
        "explanation_factors",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("result_id", sa.UUID(), nullable=False),
        sa.Column("condition", sa.Text(), nullable=False),
        sa.Column("modality", sa.Text(), nullable=False),
        sa.Column("feature_label", sa.Text(), nullable=False),
        sa.Column("contribution_weight", sa.REAL(), nullable=False),
        sa.Column("rank", sa.SmallInteger(), nullable=False),
        sa.CheckConstraint("condition IN ('DEPRESSION', 'PTSD')", name=op.f("ck_explanation_factors_condition_valid")),
        sa.CheckConstraint("modality IN ('TEXT', 'AUDIO')", name=op.f("ck_explanation_factors_modality_valid")),
        sa.CheckConstraint("rank BETWEEN 1 AND 3", name=op.f("ck_explanation_factors_rank_range")),
        sa.ForeignKeyConstraint(
            ["result_id"],
            ["screening_results.id"],
            name=op.f("fk_explanation_factors_result_id_screening_results"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_explanation_factors")),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("explanation_factors")
    op.drop_index("ix_results_counselor_notifications", table_name="screening_results")
    op.drop_table("screening_results")
    op.drop_index(
        "ix_responses_audio_pending", table_name="responses", postgresql_where=sa.text("audio_path IS NOT NULL")
    )
    op.drop_table("responses")
    op.drop_table("consents")
    op.drop_index("ix_sessions_participant", table_name="checkin_sessions")
    op.drop_table("checkin_sessions")
    op.drop_table("users")
    op.drop_table("questions")
