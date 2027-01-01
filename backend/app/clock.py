"""The one source of "now" (research.md §5) and of "today in Japan" (003 research.md §6).

Always call it as ``clock.utcnow()`` / ``clock.today_jst()`` (``from app import clock``),
never ``from app.clock import utcnow``, so tests can replace it.
"""

from datetime import date, datetime, timedelta, timezone

# Japan has a fixed offset of UTC+9 and no daylight saving, so no time zone database
# (zoneinfo / tzdata) is needed (003 research.md §6).
JST_OFFSET = timedelta(hours=9)


def utcnow() -> datetime:
    """The current time, timezone-aware, in UTC."""
    return datetime.now(timezone.utc)


def jst_date(utc_time: datetime) -> date:
    """The day in Japan of a time in UTC (009 FR-026: the day of the last change)."""
    return (utc_time + JST_OFFSET).date()


def today_jst() -> date:
    """Today's date in Japan (JST). Used for overdue, the closed date and the board's
    30-day window (003 FR-012, FR-013, FR-022).

    It calls utcnow() of this module, looked up at call time, so the tests' `clock`
    fixture (which replaces clock.utcnow) moves "today" too.
    """
    return jst_date(utcnow())
