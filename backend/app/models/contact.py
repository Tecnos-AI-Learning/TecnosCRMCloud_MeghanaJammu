"""The contacts table (specs/002-accounts-contacts/data-model.md contacts).

account_id is ON DELETE SET NULL: deleting an Account keeps its Contacts, without an Account.
The model declares `ondelete` too, because the tests build tables with create_all
(research.md §5). There is no one-to-many side, so no `passive_deletes` is needed.
"""

from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.account import Account
from app.models.base import Base, OwnedMixin, TimestampMixin
from app.models.user import User


class Contact(OwnedMixin, TimestampMixin, Base):
    __tablename__ = "contacts"
    __table_args__ = (
        Index("ix_contacts_last_name_first_name", "last_name", "first_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    first_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(100), nullable=True)
    account_id: Mapped[int | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="SET NULL"), nullable=True, index=True
    )

    account: Mapped[Account | None] = relationship(Account)
    owner: Mapped[User] = relationship(User)

    def __repr__(self) -> str:
        return f"<Contact id={self.id}>"
