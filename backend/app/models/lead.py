"""The leads table and its fixed lists (specs/004-leads/data-model.md, research.md §1).

- Stages, sources, Not a fit reasons and list groups live only here; the frontend gets them
  from /api/choices/lead-lists (endpoint 45). These names clash with the Opportunity lists
  (STAGES, OPEN_STAGES, ...), so they are not exported from app.models: import them from
  app.models.lead (2026-12-24, tasks.md T002).
- The three links of a converted Lead are ON DELETE SET NULL, with their constraint names
  written out (as 003's ACCOUNT_FK_NAME): a Lead never blocks a delete, and the database
  clears the link in the same statement (FR-022). The model declares them too, because the
  tests build their tables with create_all.
- converted_by_id -> users.id has no ON DELETE rule: users are never deleted.
- `leads` has two foreign keys to users (owner_id and converted_by_id), so the owner
  relationship names its column. There is no relationship to the linked records: their
  names always come from permissions.visible_records (research.md §10).
"""

from datetime import datetime
from typing import NamedTuple

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, OwnedMixin, TimestampMixin, UTCDateTime
from app.models.user import User


class LeadStage(NamedTuple):
    name: str
    is_open: bool


NEW = "New"
CONVERTED = "Converted"
NOT_A_FIT = "Not a fit"

# The fixed stages, in this order (spec "Lead stages", data-model.md "Fixed lists").
STAGES = (
    LeadStage(NEW, True),
    LeadStage("Contacted", True),
    LeadStage("Qualified", True),
    LeadStage(CONVERTED, False),
    LeadStage(NOT_A_FIT, False),
)
STAGE_NAMES = tuple(stage.name for stage in STAGES)
OPEN_STAGES = tuple(stage.name for stage in STAGES if stage.is_open)

# The fixed sources (FR-002) and Not a fit reasons (FR-008), in the spec's order. The stored
# value is the text itself.
SOURCES = ("Website", "Referral", "Exhibition", "Phone call", "Email", "Other")
NOT_A_FIT_REASONS = ("No need", "No budget", "No reply", "Wrong contact", "Duplicate", "Other")

# The groups of the Leads list (endpoint 35, FR-006); "open" is the default.
GROUPS = ("open", "not_a_fit", "converted", "all")

# The names of the three ON DELETE SET NULL foreign keys (data-model.md). Written out here
# and, separately, in migration 0005.
CONVERTED_ACCOUNT_FK_NAME = "fk_leads_converted_account_id_accounts"
CONVERTED_CONTACT_FK_NAME = "fk_leads_converted_contact_id_contacts"
CONVERTED_OPPORTUNITY_FK_NAME = "fk_leads_converted_opportunity_id_opportunities"


class Lead(OwnedMixin, TimestampMixin, Base):
    __tablename__ = "leads"
    __table_args__ = (
        Index("ix_leads_stage_created_at", "stage", "created_at"),
        Index("ix_leads_last_name_first_name", "last_name", "first_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    first_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    job_title: Mapped[str | None] = mapped_column(String(100), nullable=True)
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    source: Mapped[str | None] = mapped_column(String(20), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    stage: Mapped[str] = mapped_column(String(20), nullable=False)
    not_a_fit_reason: Mapped[str | None] = mapped_column(String(30), nullable=True)
    not_a_fit_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    converted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True, index=True)
    converted_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )
    converted_account_id: Mapped[int | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="SET NULL", name=CONVERTED_ACCOUNT_FK_NAME),
        nullable=True,
        index=True,
    )
    converted_contact_id: Mapped[int | None] = mapped_column(
        ForeignKey("contacts.id", ondelete="SET NULL", name=CONVERTED_CONTACT_FK_NAME),
        nullable=True,
        index=True,
    )
    converted_opportunity_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "opportunities.id", ondelete="SET NULL", name=CONVERTED_OPPORTUNITY_FK_NAME
        ),
        nullable=True,
        index=True,
    )

    owner: Mapped[User] = relationship(User, foreign_keys="Lead.owner_id")

    def __repr__(self) -> str:
        return f"<Lead id={self.id}>"
