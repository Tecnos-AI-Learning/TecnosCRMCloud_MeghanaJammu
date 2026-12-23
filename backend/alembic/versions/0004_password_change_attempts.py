"""password_change_attempts

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-23

Table from specs/001-foundation/data-model.md (review fix (b), research.md §18 (b)): wrong
current passwords on "My Password", one row at most per user. Names follow the naming
convention in app/models/base.py. No change to other tables.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: Union[str, Sequence[str], None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# UTC datetime without time zone; microseconds on MySQL (same as app.models.base.UTCDateTime).
UTC_DATETIME = sa.DateTime().with_variant(mysql.DATETIME(fsp=6), "mysql")


def upgrade() -> None:
    op.create_table(
        "password_change_attempts",
        sa.Column("user_id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("failed_count", sa.Integer(), nullable=False),
        sa.Column("window_started_at", UTC_DATETIME, nullable=False),
        sa.Column("blocked_until", UTC_DATETIME, nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_password_change_attempts_user_id_users")
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_password_change_attempts")),
    )


def downgrade() -> None:
    op.drop_table("password_change_attempts")
