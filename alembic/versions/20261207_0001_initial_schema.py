"""Create users, GPUs, bookings and audit logs.

Revision ID: 20261207_0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261207_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("username", sa.String(80), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(5), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("username", name="uq_users_username"),
        sa.CheckConstraint("char_length(btrim(username)) > 0", name="ck_users_username_nonempty"),
        sa.CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
    )
    op.create_table(
        "gpus",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("hostname", sa.String(120), nullable=False),
        sa.Column("model", sa.String(120), nullable=False),
        sa.Column("vram_gb", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(11), server_default="active", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("hostname", "name", name="uq_gpus_hostname_name"),
        sa.CheckConstraint(
            "char_length(btrim(name)) > 0 AND char_length(btrim(hostname)) > 0 "
            "AND char_length(btrim(model)) > 0",
            name="ck_gpus_fields_nonempty",
        ),
        sa.CheckConstraint("vram_gb > 0", name="ck_gpus_vram_positive"),
        sa.CheckConstraint("status IN ('active', 'maintenance', 'inactive')", name="ck_gpus_status"),
    )
    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("gpu_id", sa.Integer(), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("purpose", sa.String(500), nullable=False),
        sa.Column("status", sa.String(9), server_default="pending", nullable=False),
        sa.Column("reviewed_by", sa.Integer(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_reason", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_bookings_user"),
        sa.ForeignKeyConstraint(["gpu_id"], ["gpus.id"], name="fk_bookings_gpu"),
        sa.ForeignKeyConstraint(["reviewed_by"], ["users.id"], name="fk_bookings_reviewer"),
        sa.CheckConstraint("start_at < end_at", name="ck_bookings_time_order"),
        sa.CheckConstraint("char_length(btrim(purpose)) > 0", name="ck_bookings_purpose_nonempty"),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'cancelled')", name="ck_bookings_status"
        ),
    )
    op.create_index("ix_bookings_gpu_status_start", "bookings", ["gpu_id", "status", "start_at"])
    op.create_index("ix_bookings_user_created_id", "bookings", ["user_id", "created_at", "id"])
    op.create_index("ix_bookings_status_created_id", "bookings", ["status", "created_at", "id"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("target_type", sa.String(7), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=False),
        sa.Column("detail", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name="fk_audit_logs_actor"),
        sa.CheckConstraint("target_type IN ('booking', 'gpu')", name="ck_audit_logs_target_type"),
        sa.CheckConstraint("jsonb_typeof(detail) = 'object'", name="ck_audit_logs_detail_object"),
    )
    op.create_index("ix_audit_logs_created_id", "audit_logs", ["created_at", "id"])
    op.create_index("ix_audit_logs_action_created_id", "audit_logs", ["action", "created_at", "id"])
    op.create_index("ix_audit_logs_target_type_created_id", "audit_logs", ["target_type", "created_at", "id"])
    op.create_index("ix_audit_logs_target_id_created_id", "audit_logs", ["target_id", "created_at", "id"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("bookings")
    op.drop_table("gpus")
    op.drop_table("users")
