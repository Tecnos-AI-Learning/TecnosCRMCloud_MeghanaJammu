"""the Forecast of an Opportunity

Revision ID: 0008
Revises: 0007
Create Date: 2027-01-01

From specs/007-expected-revenue/data-model.md and research.md §1. The default is written out
here, so this migration never changes with the app; it must be the same text as DEFAULT_FORECAST
in app/models/opportunity.py (alembic check does not compare it).

One single step: MySQL fills the existing rows while it adds the column. There is no UPDATE, so
updated_at does not change. The server default stays, so code that does not know the column can
still create Opportunities.

The downgrade loses every chosen Forecast for good.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0008"
down_revision: Union[str, Sequence[str], None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "opportunities",
        sa.Column("forecast", sa.String(length=20), server_default="By stage", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("opportunities", "forecast")
