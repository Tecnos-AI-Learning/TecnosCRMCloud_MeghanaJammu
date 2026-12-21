"""The one source of "now" (research.md §5).

Always call it as ``clock.utcnow()`` (``from app import clock``), never
``from app.clock import utcnow``, so tests can replace it.
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """The current time, timezone-aware, in UTC."""
    return datetime.now(timezone.utc)
