"""add teacher invites rate limit buckets and pending membership

Revision ID: c93ddbdc31ba
Revises: cbd677cbccb5
Create Date: 2026-12-26 13:29:34.430005
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c93ddbdc31ba"
down_revision: str | None = "cbd677cbccb5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "rate_limit_buckets",
        sa.Column("key", sa.String(length=160), nullable=False),
        sa.Column("window_start", sa.Integer(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )
    op.create_table(
        "teacher_invites",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("email_hint", sa.String(length=255), nullable=False),
        sa.Column("school_name", sa.String(length=160), nullable=False),
        sa.Column("created_by_user_id", sa.Integer(), nullable=False),
        sa.Column("used_by_user_id", sa.Integer(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["used_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("teacher_invites", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_teacher_invites_code_hash"), ["code_hash"], unique=True
        )
        batch_op.create_index(
            batch_op.f("ix_teacher_invites_created_by_user_id"),
            ["created_by_user_id"],
            unique=False,
        )
    with op.batch_alter_table("class_memberships", schema=None) as batch_op:
        batch_op.drop_constraint("ck_membership_status", type_="check")
        batch_op.create_check_constraint(
            "ck_membership_status",
            "status IN ('pending', 'active', 'removed', 'declined')",
        )


def downgrade() -> None:
    with op.batch_alter_table("class_memberships", schema=None) as batch_op:
        batch_op.drop_constraint("ck_membership_status", type_="check")
        batch_op.create_check_constraint(
            "ck_membership_status",
            "status IN ('active', 'removed')",
        )
    with op.batch_alter_table("teacher_invites", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_teacher_invites_created_by_user_id"))
        batch_op.drop_index(batch_op.f("ix_teacher_invites_code_hash"))
    op.drop_table("teacher_invites")
    op.drop_table("rate_limit_buckets")
