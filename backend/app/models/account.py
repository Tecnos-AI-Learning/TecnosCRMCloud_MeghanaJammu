"""The accounts table (specs/002-accounts-contacts/data-model.md accounts).

There is no `contacts` collection on Account: an Account's Contacts are always read with a
query through permissions.visible_records (research.md §1).
"""

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, OwnedMixin, TimestampMixin
from app.models.user import User

# The fixed industry list, in the spec's order (FR-022). The stored value is the text itself.
INDUSTRIES = (
    "Manufacturing",
    "IT and Software",
    "Finance and Insurance",
    "Retail and Wholesale",
    "Healthcare",
    "Education",
    "Construction and Real Estate",
    "Transport and Logistics",
    "Government and Public",
    "Other",
)


class Account(OwnedMixin, TimestampMixin, Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    industry: Mapped[str | None] = mapped_column(String(50), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    street: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    prefecture_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    owner: Mapped[User] = relationship(User)

    def __repr__(self) -> str:
        return f"<Account id={self.id}>"
