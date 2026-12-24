"""leads

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-24

Table from specs/004-leads/data-model.md. Names follow the naming convention in
app/models/base.py and are written out here, so this migration never changes with the app.
The three links of a converted Lead are ON DELETE SET NULL, with the names
fk_leads_converted_account_id_accounts, fk_leads_converted_contact_id_contacts and
fk_leads_converted_opportunity_id_opportunities (the same names as the constants in
app/models/lead.py): a Lead never blocks a delete (research.md §1). converted_by_id has no
ON DELETE rule. Every foreign key column has its own index. No change to other tables.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# UTC datetime without time zone; microseconds on MySQL (same as app.models.base.UTCDateTime).
UTC_DATETIME = sa.DateTime().with_variant(mysql.DATETIME(fsp=6), "mysql")


def upgrade() -> None:
    op.create_table(
        "leads",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=True),
        sa.Column("last_name", sa.String(length=100), nullable=False),
        sa.Column("company", sa.String(length=255), nullable=False),
        sa.Column("job_title", sa.String(length=100), nullable=True),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("phone", sa.String(length=40), nullable=True),
        sa.Column("source", sa.String(length=20), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("stage", sa.String(length=20), nullable=False),
        sa.Column("not_a_fit_reason", sa.String(length=30), nullable=True),
        sa.Column("not_a_fit_note", sa.String(length=1000), nullable=True),
        sa.Column("converted_at", UTC_DATETIME, nullable=True),
        sa.Column("converted_by_id", sa.Integer(), nullable=True),
        sa.Column("converted_account_id", sa.Integer(), nullable=True),
        sa.Column("converted_contact_id", sa.Integer(), nullable=True),
        sa.Column("converted_opportunity_id", sa.Integer(), nullable=True),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("created_at", UTC_DATETIME, nullable=False),
        sa.Column("updated_at", UTC_DATETIME, nullable=False),
        sa.ForeignKeyConstraint(
            ["converted_by_id"], ["users.id"], name=op.f("fk_leads_converted_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["converted_account_id"],
            ["accounts.id"],
            name=op.f("fk_leads_converted_account_id_accounts"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["converted_contact_id"],
            ["contacts.id"],
            name=op.f("fk_leads_converted_contact_id_contacts"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["converted_opportunity_id"],
            ["opportunities.id"],
            name=op.f("fk_leads_converted_opportunity_id_opportunities"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name=op.f("fk_leads_owner_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leads")),
    )
    op.create_index(
        "ix_leads_stage_created_at", "leads", ["stage", "created_at"], unique=False
    )
    op.create_index(
        "ix_leads_last_name_first_name", "leads", ["last_name", "first_name"], unique=False
    )
    op.create_index(op.f("ix_leads_converted_at"), "leads", ["converted_at"], unique=False)
    op.create_index(op.f("ix_leads_owner_id"), "leads", ["owner_id"], unique=False)
    op.create_index(
        op.f("ix_leads_converted_by_id"), "leads", ["converted_by_id"], unique=False
    )
    op.create_index(
        op.f("ix_leads_converted_account_id"), "leads", ["converted_account_id"], unique=False
    )
    op.create_index(
        op.f("ix_leads_converted_contact_id"), "leads", ["converted_contact_id"], unique=False
    )
    op.create_index(
        op.f("ix_leads_converted_opportunity_id"),
        "leads",
        ["converted_opportunity_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("leads")
