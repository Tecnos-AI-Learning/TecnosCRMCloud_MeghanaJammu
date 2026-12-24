"""The activities table and its fixed list (specs/009-activities/data-model.md, research.md §1).

- An Activity belongs to exactly one Account or exactly one Opportunity, and this never
  changes. There is NO database CHECK for it: MySQL does not allow a CHECK on columns with a
  foreign key action. Only the service makes sure of it (developer, plan review Q1).
- Both links are ON DELETE CASCADE, with their constraint names written out (as 003's
  ACCOUNT_FK_NAME): the database deletes the Activities in the same statement as their
  record (FR-012). The model declares it too, because the tests build their tables with
  create_all.
- Account and Opportunity get no `activities` collection: the Activities of a record are
  always read through permissions.visible_records.
- owner_id is the user who logged the Activity ("Logged by"). It gives no rights: those
  follow the Account or Opportunity (research.md §2).
- ACTIVITY_TYPES is not exported from app.models: import it from app.models.activity.
"""

from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.account import Account
from app.models.base import Base, OwnedMixin, TimestampMixin
from app.models.opportunity import Opportunity
from app.models.user import User

# The fixed types, in the spec's order (FR-003). The stored value is the text itself.
ACTIVITY_TYPES = ("Call", "Visit", "Email", "Note")

# The names of the two ON DELETE CASCADE foreign keys (data-model.md). Written out here and,
# separately, in migration 0006.
ACCOUNT_FK_NAME = "fk_activities_account_id_accounts"
OPPORTUNITY_FK_NAME = "fk_activities_opportunity_id_opportunities"


class Activity(OwnedMixin, TimestampMixin, Base):
    __tablename__ = "activities"
    # The first two also serve the foreign keys; ix_activities_owner_id comes from OwnedMixin.
    __table_args__ = (
        Index("ix_activities_account_id_activity_date", "account_id", "activity_date"),
        Index("ix_activities_opportunity_id_activity_date", "opportunity_id", "activity_date"),
        Index("ix_activities_is_done_due_date", "is_done", "due_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    activity_date: Mapped[date] = mapped_column(Date, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    next_action: Mapped[str | None] = mapped_column(String(255), nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_done: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    account_id: Mapped[int | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="CASCADE", name=ACCOUNT_FK_NAME), nullable=True
    )
    opportunity_id: Mapped[int | None] = mapped_column(
        ForeignKey("opportunities.id", ondelete="CASCADE", name=OPPORTUNITY_FK_NAME),
        nullable=True,
    )

    owner: Mapped[User] = relationship(User)
    account: Mapped[Account | None] = relationship(Account)
    opportunity: Mapped[Opportunity | None] = relationship(Opportunity)

    def __repr__(self) -> str:
        return f"<Activity id={self.id}>"
