"""The opportunities table and its fixed lists (specs/003-opportunities/data-model.md).

- Stages and lost reasons live only here; the frontend gets them from /api/choices
  (research.md §3). Probability, open / closed and overdue are not stored.
- account_id is ON DELETE RESTRICT, with the constraint name written out (ACCOUNT_FK_NAME):
  deleting an Account that any Opportunity uses is refused by the database, and the Account
  delete recognises that refusal by this name (research.md §10). The model declares it too,
  because the tests build their tables with create_all.
- There is no Account relationship used for answers and no Account.opportunities: the
  Account's name always comes from permissions.visible_records (research.md §1).
"""

from datetime import date
from decimal import Decimal
from typing import NamedTuple

from sqlalchemy import CHAR, Date, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, OwnedMixin, TimestampMixin
from app.models.user import User


class Stage(NamedTuple):
    name: str
    probability: int
    is_closed: bool


# The fixed stages, in this order (spec FR-007, data-model.md "Fixed lists").
STAGES = (
    Stage("New", 10, False),
    Stage("Discovery", 25, False),
    Stage("Proposal", 50, False),
    Stage("Negotiation", 75, False),
    Stage("Won", 100, True),
    Stage("Lost", 0, True),
)
STAGE_NAMES = tuple(stage.name for stage in STAGES)
OPEN_STAGES = tuple(stage.name for stage in STAGES if not stage.is_closed)
CLOSED_STAGES = tuple(stage.name for stage in STAGES if stage.is_closed)
PROBABILITY = {stage.name: stage.probability for stage in STAGES}

# The fixed lost reasons, in the spec's order (FR-017). The stored value is the text itself.
LOST_REASONS = (
    "Price",
    "Competitor",
    "No budget",
    "No decision",
    "Not a good fit",
    "Other",
)

# How an open deal counts in the expected revenue, in this order (007 FR-001). The screen has the
# same list in frontend/src/forecasts.js: change both together. The default is also written out
# in migration 0008.
FORECASTS = ("By stage", "Commit", "Not counted")
DEFAULT_FORECAST = "By stage"

# The only currency in 003 (FR-010).
DEFAULT_CURRENCY = "JPY"

# The name of the foreign key opportunities.account_id -> accounts.id. Used by the model,
# by migration 0003 (written out there) and by the Account delete (research.md §10).
ACCOUNT_FK_NAME = "fk_opportunities_account_id_accounts"


class Opportunity(OwnedMixin, TimestampMixin, Base):
    __tablename__ = "opportunities"
    __table_args__ = (
        Index("ix_opportunities_stage_expected_close_date", "stage", "expected_close_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT", name=ACCOUNT_FK_NAME),
        nullable=False,
        index=True,
    )
    stage: Mapped[str] = mapped_column(String(20), nullable=False)
    forecast: Mapped[str] = mapped_column(
        String(20), nullable=False, default=DEFAULT_FORECAST, server_default=DEFAULT_FORECAST
    )
    amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    currency_code: Mapped[str] = mapped_column(CHAR(3), nullable=False, default=DEFAULT_CURRENCY)
    expected_close_date: Mapped[date] = mapped_column(Date, nullable=False)
    closed_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    lost_reason: Mapped[str | None] = mapped_column(String(30), nullable=True)
    lost_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    owner: Mapped[User] = relationship(User)

    def __repr__(self) -> str:
        return f"<Opportunity id={self.id}>"
