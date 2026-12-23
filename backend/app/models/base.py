"""Declarative base and shared column mixins (data-model.md)."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, MetaData
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column
from sqlalchemy.types import TypeDecorator

from app import clock

# Stable constraint names, so Alembic migrations name things the same way every time.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class UTCDateTime(TypeDecorator):
    """A datetime stored in UTC without a time zone, read back as timezone-aware UTC.

    MySQL DATETIME has no time zone, so values are converted to UTC before saving and
    marked as UTC after loading. Saving a naive datetime is refused, to catch mistakes.
    """

    impl = DateTime
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "mysql":
            return dialect.type_descriptor(mysql.DATETIME(fsp=6))
        return dialect.type_descriptor(DateTime())

    def process_bind_param(self, value: datetime | None, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("UTCDateTime needs a timezone-aware datetime (use clock.utcnow()).")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc)


def _now() -> datetime:
    # Looked up at call time, so a test that replaces clock.utcnow is respected.
    return clock.utcnow()


class TimestampMixin:
    """created_at (set on insert) and updated_at (set on insert and every update)."""

    created_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=_now, onupdate=_now
    )


class AttemptWindowMixin:
    """The three columns of a counted-attempts table: login_attempts and
    password_change_attempts (data-model.md; research.md §5, §18). The rules that use them are
    in app/services/attempt_limits.py, once for both tables."""

    # Failures in the current window.
    failed_count: Mapped[int] = mapped_column(Integer, nullable=False)
    # The first failure of the current window (the window is fixed from here).
    window_started_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    # Set when failed_count reaches LOGIN_MAX_FAILURES; null otherwise.
    blocked_until: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class OwnedMixin:
    """owner_id -> users.id, required on every business table from feature 002
    (constitution III, data-model.md OwnedMixin)."""

    @declared_attr
    def owner_id(cls) -> Mapped[int]:
        return mapped_column(ForeignKey("users.id"), nullable=False, index=True)
