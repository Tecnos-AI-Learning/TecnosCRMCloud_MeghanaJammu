"""All models, imported here so Base.metadata knows every table (Alembic, tests)."""

from app.models.base import Base, OwnedMixin, TimestampMixin, UTCDateTime
from app.models.login_attempt import LoginAttempt
from app.models.user import USER_TYPE_ADMIN, USER_TYPE_STANDARD, USER_TYPES, User, normalize_email

__all__ = [
    "Base",
    "LoginAttempt",
    "OwnedMixin",
    "TimestampMixin",
    "USER_TYPES",
    "USER_TYPE_ADMIN",
    "USER_TYPE_STANDARD",
    "UTCDateTime",
    "User",
    "normalize_email",
]
