"""The users table (data-model.md users). Users are never deleted (FR-011).

005 (specs/005-roles-access/data-model.md, research.md §1): `role` replaces the user type of
001, and a Sales Rep has a manager. The database does NOT check that the manager is an active
Sales Manager, or that only a Sales Rep has one: services/user_service.py does, under the lock
of services/user_lock.py. There is no `team` collection: a team is always asked for with a query.
"""

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

# The four fixed roles (005 FR-001). The stored value is the text itself.
ROLE_SALES_REP = "Sales Rep"
ROLE_SALES_MANAGER = "Sales Manager"
ROLE_CEO = "CEO"
ROLE_ADMINISTRATOR = "Administrator"
ROLES = (ROLE_SALES_REP, ROLE_SALES_MANAGER, ROLE_CEO, ROLE_ADMINISTRATOR)


def normalize_email(email: str) -> str:
    """Emails are trimmed and lower-cased before saving and before every lookup
    (data-model.md users.email, research.md §9)."""
    return email.strip().lower()


class User(TimestampMixin, Base):
    __tablename__ = "users"
    # Names written out here and, separately, in migration 0007.
    __table_args__ = (Index("ix_users_manager_id", "manager_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Stored trimmed and lower-cased (research.md §9).
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    # bcrypt hash only; never returned or logged.
    password_hash: Mapped[str] = mapped_column(String(60), nullable=False)
    # One of ROLES.
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    # Only for a Sales Rep: an active Sales Manager. Null for a Sales Rep from before 005.
    manager_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", name="fk_users_manager_id_users"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    # Carried in the token as "tv"; raised to end all of this user's logins (research.md §2).
    token_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )

    manager: Mapped["User | None"] = relationship("User", remote_side=[id])

    def __repr__(self) -> str:
        # No email or password hash here, so a logged object reveals nothing.
        return f"<User id={self.id}>"
