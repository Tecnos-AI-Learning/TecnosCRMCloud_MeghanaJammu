"""The users table (data-model.md users). Users are never deleted (FR-011)."""

from sqlalchemy import Boolean, Integer, String, true
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin

USER_TYPE_ADMIN = "admin"
USER_TYPE_STANDARD = "standard"
USER_TYPES = (USER_TYPE_ADMIN, USER_TYPE_STANDARD)


def normalize_email(email: str) -> str:
    """Emails are trimmed and lower-cased before saving and before every lookup
    (data-model.md users.email, research.md §9)."""
    return email.strip().lower()


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Stored trimmed and lower-cased (research.md §9).
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    # bcrypt hash only; never returned or logged.
    password_hash: Mapped[str] = mapped_column(String(60), nullable=False)
    user_type: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    # Carried in the token as "tv"; raised to end all of this user's logins (research.md §2).
    token_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )

    def __repr__(self) -> str:
        # No email or password hash here, so a logged object reveals nothing.
        return f"<User id={self.id}>"
