"""Expired login_attempts and password_change_attempts rows are deleted (FR-003 note;
data-model.md; research.md §18 (e); added 2026-12-23, T068).

Expired = the window has passed AND there is no block or the block has ended. The cleanup
runs after a failure has been counted and committed (login or My Password), deletes at most
100 rows per table each time, and never changes the answer. Every test uses the clock fixture.
"""

import logging
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.models import LoginAttempt, PasswordChangeAttempt
from app.services import attempt_limits, login_throttle

PASSWORD = "correct-password"

# name -> (minutes since the window started, block end in minutes from now or None), expired?
CASES = {
    "window-passed": ((20, None), True),
    "window-ends-now": ((15, None), True),  # exactly at the window end: passed
    "block-ended": ((40, -5), True),
    "block-ends-now": ((30, 0), True),  # exactly at the block end: ended
    "in-window": ((14, None), False),
    "still-blocked": ((20, 1), False),
    "in-window-and-blocked": ((5, 10), False),
}
EXPIRED = {name for name, (_, expired) in CASES.items() if expired}
KEPT = set(CASES) - EXPIRED


def _values(clock, started_minutes_ago, block_ends_in):
    return {
        "failed_count": 3,
        "window_started_at": clock.now - timedelta(minutes=started_minutes_ago),
        "blocked_until": None if block_ends_in is None else clock.now + timedelta(minutes=block_ends_in),
    }


@pytest.fixture
def rows(db, make_user, clock):
    """One login_attempts row (email "<case>@example.com") and one password_change_attempts
    row (a user named "<case>") for every case in CASES. Returns {case: user id}."""
    user_ids = {}
    for name, ((started, block), _) in CASES.items():
        user = make_user(full_name=name, email=f"user-{name}@example.com")
        user_ids[name] = user.id
        db.add(LoginAttempt(email=f"{name}@example.com", **_values(clock, started, block)))
        db.add(PasswordChangeAttempt(user_id=user.id, **_values(clock, started, block)))
    db.commit()
    return user_ids


def _login_cases_left(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    emails = db.scalars(select(LoginAttempt.email))
    return {e.removesuffix("@example.com") for e in emails if e.removesuffix("@example.com") in CASES}


def _password_cases_left(db, user_ids):
    db.rollback()
    by_id = {user_id: name for name, user_id in user_ids.items()}
    return {by_id[i] for i in db.scalars(select(PasswordChangeAttempt.user_id)) if i in by_id}


def _wrong_login(client, email="trigger@example.com"):
    return client.post("/api/auth/login", json={"email": email, "password": "wrong-password"})


def test_a_failed_login_deletes_expired_rows_in_both_tables(client, db, rows, clock):
    assert _login_cases_left(db) == set(CASES)

    assert _wrong_login(client).status_code == 401

    assert _login_cases_left(db) == KEPT
    assert _password_cases_left(db, rows) == KEPT
    assert db.get(LoginAttempt, "trigger@example.com").failed_count == 1  # counted, kept


def test_a_wrong_current_password_deletes_expired_rows_in_both_tables(
    client, db, rows, make_user, auth_header, clock
):
    me = make_user(email="ken@example.com", password=PASSWORD)
    response = client.put(
        "/api/me/password",
        json={"current_password": "wrong-password", "new_password": "brand-new-password"},
        headers=auth_header(me),
    )

    assert response.status_code == 422
    assert _login_cases_left(db) == KEPT
    assert _password_cases_left(db, rows) == KEPT
    assert db.get(PasswordChangeAttempt, me.id).failed_count == 1


def test_nothing_is_deleted_without_a_counted_failure(client, db, rows, make_user, clock):
    make_user(email="aiko@example.com", password=PASSWORD)
    assert client.post(
        "/api/auth/login", json={"email": "aiko@example.com", "password": PASSWORD}
    ).status_code == 200
    # A try during a block is not counted either.
    assert _wrong_login(client, "still-blocked@example.com").status_code == 429

    assert _login_cases_left(db) == set(CASES)
    assert _password_cases_left(db, rows) == set(CASES)


def test_at_most_100_rows_per_table_are_deleted_each_time(client, db, bulk_insert, clock):
    old = _values(clock, 60, None)
    bulk_insert(LoginAttempt, [{"email": f"old{n}@example.com", **old} for n in range(105)])

    def old_rows_left():
        db.rollback()
        return db.scalar(
            select(func.count()).select_from(LoginAttempt).where(LoginAttempt.email.like("old%"))
        )

    assert _wrong_login(client).status_code == 401
    assert old_rows_left() == 5
    assert _wrong_login(client).status_code == 401
    assert old_rows_left() == 0


def test_a_row_that_gets_a_new_failure_during_the_cleanup_is_kept(
    db, rows, clock, monkeypatch, TestSession
):
    # 2026-12-23, T069 (review finding F9): between the read of the keys and the DELETE, a
    # login for an expired email fails again and starts a new window. The DELETE repeats the
    # expiry condition, so that row is kept.
    email = "window-passed@example.com"
    triggered = []

    with TestSession() as cleanup:
        real_scalars = cleanup.scalars

        def read_keys_then_a_new_failure(statement, *args, **kwargs):
            keys = list(real_scalars(statement, *args, **kwargs))
            if not triggered and email in keys:
                triggered.append(email)
                with TestSession() as other:  # another request, committed in between
                    login_throttle.record_failure(other, email)
                    other.commit()
            return keys

        monkeypatch.setattr(cleanup, "scalars", read_keys_then_a_new_failure)
        attempt_limits.delete_expired(cleanup)

    assert triggered == [email]
    assert _login_cases_left(db) == KEPT | {"window-passed"}
    row = db.get(LoginAttempt, email)
    assert (row.failed_count, row.window_started_at, row.blocked_until) == (1, clock.now, None)
    assert _password_cases_left(db, rows) == KEPT  # the other expired rows are still deleted


def test_a_failing_cleanup_does_not_change_the_answer(client, db, rows, monkeypatch, caplog, clock):
    def broken(db_session, model, now):
        raise RuntimeError("database trouble for trigger@example.com")

    monkeypatch.setattr(attempt_limits, "_delete_expired_rows", broken)

    with caplog.at_level(logging.WARNING, logger="app.attempt_limits"):
        response = _wrong_login(client)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    db.rollback()
    assert db.get(LoginAttempt, "trigger@example.com").failed_count == 1  # still counted
    assert _login_cases_left(db) == set(CASES)  # nothing deleted
    messages = [r.getMessage() for r in caplog.records if r.name == "app.attempt_limits"]
    assert messages == ["Deleting expired attempt rows failed (RuntimeError); nothing was deleted."]
    assert "@" not in caplog.text  # no email in the log

    # The next failure is counted normally.
    assert _wrong_login(client).status_code == 401
    db.rollback()
    assert db.get(LoginAttempt, "trigger@example.com").failed_count == 2


def test_a_cleanup_that_fails_halfway_is_rolled_back(client, db, rows, monkeypatch, clock):
    real = attempt_limits._delete_expired_rows

    def fails_on_the_second_table(db_session, model, now):
        if model is PasswordChangeAttempt:
            raise RuntimeError("second table failed")
        real(db_session, model, now)

    monkeypatch.setattr(attempt_limits, "_delete_expired_rows", fails_on_the_second_table)

    assert _wrong_login(client).status_code == 401

    # The login_attempts deletions of the same cleanup were rolled back too.
    assert _login_cases_left(db) == set(CASES)
    assert _password_cases_left(db, rows) == set(CASES)
