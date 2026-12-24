"""activities

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-24

Table from specs/009-activities/data-model.md. Names follow the naming convention in
app/models/base.py and are written out here, so this migration never changes with the app.
The two links are ON DELETE CASCADE, with the names fk_activities_account_id_accounts and
fk_activities_opportunity_id_opportunities (the same names as the constants in
app/models/activity.py): an Activity is deleted with its record (research.md §1). There is no
CHECK for "exactly one record": MySQL does not allow it on these columns. No change to other
tables.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: Union[str, Sequence[str], None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# UTC datetime without time zone; microseconds on MySQL (same as app.models.base.UTCDateTime).
UTC_DATETIME = sa.DateTime().with_variant(mysql.DATETIME(fsp=6), "mysql")


def upgrade() -> None:
    op.create_table(
        "activities",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("type", sa.String(length=20), nullable=False),
        sa.Column("activity_date", sa.Date(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("next_action", sa.String(length=255), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("is_done", sa.Boolean(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=True),
        sa.Column("opportunity_id", sa.Integer(), nullable=True),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("created_at", UTC_DATETIME, nullable=False),
        sa.Column("updated_at", UTC_DATETIME, nullable=False),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["accounts.id"],
            name=op.f("fk_activities_account_id_accounts"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["opportunity_id"],
            ["opportunities.id"],
            name=op.f("fk_activities_opportunity_id_opportunities"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], name=op.f("fk_activities_owner_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_activities")),
    )
    op.create_index(
        "ix_activities_account_id_activity_date",
        "activities",
        ["account_id", "activity_date"],
        unique=False,
    )
    op.create_index(
        "ix_activities_opportunity_id_activity_date",
        "activities",
        ["opportunity_id", "activity_date"],
        unique=False,
    )
    op.create_index(op.f("ix_activities_owner_id"), "activities", ["owner_id"], unique=False)
    op.create_index(
        "ix_activities_is_done_due_date", "activities", ["is_done", "due_date"], unique=False
    )


def downgrade() -> None:
    op.drop_table("activities")
