"""The password_change_attempts table (data-model.md password_change_attempts; research.md
§18 (b); added 2026-12-23, review fix (b)).

Counts one user's wrong current passwords on "My Password". Keyed by the user id, with the
same three columns (AttemptWindowMixin) and the same rules as login_attempts, but separate
from it in both directions.
"""

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import AttemptWindowMixin, Base


class PasswordChangeAttempt(AttemptWindowMixin, Base):
    __tablename__ = "password_change_attempts"

    # Users are never deleted (FR-011), so the foreign key needs no ON DELETE rule.
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), primary_key=True, autoincrement=False
    )
