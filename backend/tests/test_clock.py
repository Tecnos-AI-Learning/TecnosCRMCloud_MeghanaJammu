"""clock.today_jst(): today's date in Japan (003 FR-013, research.md §6; spec Edge Cases
"closed date at 00:30 JST"). Uses the `clock` fixture, never the PC's real date."""

from datetime import date, datetime, timezone

from app import clock as app_clock


def test_0030_jst_is_already_the_next_day(clock):
    clock.now = datetime(2026, 12, 22, 15, 30, tzinfo=timezone.utc)  # 00:30 JST, Dec 23
    assert app_clock.today_jst() == date(2026, 12, 23)


def test_one_minute_before_midnight_jst_is_still_the_same_day(clock):
    clock.now = datetime(2026, 12, 22, 14, 59, tzinfo=timezone.utc)  # 23:59 JST, Dec 22
    assert app_clock.today_jst() == date(2026, 12, 22)


def test_midnight_jst_starts_the_new_day(clock):
    clock.now = datetime(2026, 12, 22, 15, 0, tzinfo=timezone.utc)  # 00:00 JST, Dec 23
    assert app_clock.today_jst() == date(2026, 12, 23)


def test_moving_the_clock_moves_today(clock):
    clock.now = datetime(2026, 12, 22, 14, 0, tzinfo=timezone.utc)
    assert app_clock.today_jst() == date(2026, 12, 22)
    clock.advance(hours=1, minutes=30)  # 15:30 UTC = 00:30 JST
    assert app_clock.today_jst() == date(2026, 12, 23)
    clock.advance(days=30)
    assert app_clock.today_jst() == date(2027, 1, 22)


def test_today_jst_is_a_date_not_a_datetime(clock):
    assert type(app_clock.today_jst()) is date


def test_jst_date_is_the_day_in_japan():
    """009 FR-026: the day of a saved time."""
    assert app_clock.jst_date(datetime(2026, 12, 10, 14, 59, tzinfo=timezone.utc)) == date(2026, 12, 10)
    assert app_clock.jst_date(datetime(2026, 12, 10, 15, 0, tzinfo=timezone.utc)) == date(2026, 12, 11)
