"""The login_attempts table (data-model.md login_attempts, research.md §5).

Keyed by the normalised email as typed at login, which may belong to no user,
so there is no foreign key to users. The other three columns come from AttemptWindowMixin
(shared with password_change_attempts, 2026-12-23).
"""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import AttemptWindowMixin, Base


class LoginAttempt(AttemptWindowMixin, Base):
    __tablename__ = "login_attempts"

    email: Mapped[str] = mapped_column(String(254), primary_key=True)
