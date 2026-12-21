"""Login blocking per email (US1-4, US1-5, US1-10, US1-11; FR-003; research.md §5)."""

from datetime import timedelta

from app.models import LoginAttempt
from app.services import auth_service

PASSWORD = "correct-password"
BLOCKED = {
    "error": {
        "code": "login_blocked",
        "message": "Too many failed attempts. Login is blocked for 15 minutes; please try again later.",
    }
}


def _login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def _fail(client, email, times):
    for _ in range(times):
        assert _login(client, email, "wrong-password").status_code == 401


def _row(db, email):
    # End the test session's transaction, so it sees what the requests committed
    # (MySQL's REPEATABLE READ keeps showing the old snapshot otherwise).
    db.rollback()
    return db.get(LoginAttempt, email)


def test_five_failures_block_even_the_correct_password(client, make_user, clock):
    make_user(email="aiko@example.com")
    _fail(client, "aiko@example.com", 5)

    response = _login(client, "aiko@example.com", PASSWORD)
    assert response.status_code == 429
    assert response.json() == BLOCKED


def test_four_failures_do_not_block(client, make_user, clock):
    make_user(email="aiko@example.com")
    _fail(client, "aiko@example.com", 4)
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 200


def test_login_works_again_15_minutes_after_the_block_started(client, make_user, clock):
    make_user(email="aiko@example.com")
    _fail(client, "aiko@example.com", 5)

    clock.advance(minutes=14, seconds=59)
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 429

    clock.advance(seconds=1)
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 200


def test_the_window_is_fixed_from_the_first_failure(client, make_user, db, clock):
    make_user(email="aiko@example.com")
    _fail(client, "aiko@example.com", 1)
    clock.advance(minutes=10)
    _fail(client, "aiko@example.com", 3)  # 4 failures in the window so far

    # 16 minutes after the first failure the window has passed: a new one starts.
    clock.advance(minutes=6)
    _fail(client, "aiko@example.com", 1)
    row = _row(db, "aiko@example.com")
    assert row.failed_count == 1
    assert row.window_started_at == clock.now
    assert row.blocked_until is None

    _fail(client, "aiko@example.com", 3)  # 4 in the new window: still not blocked
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 200


def test_failures_late_in_the_window_still_count(client, make_user, clock):
    make_user(email="aiko@example.com")
    _fail(client, "aiko@example.com", 4)
    clock.advance(minutes=14)
    _fail(client, "aiko@example.com", 1)
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 429


def test_attempts_during_a_block_neither_count_nor_extend_it(
    client, make_user, db, clock, monkeypatch
):
    make_user(email="aiko@example.com")
    _fail(client, "aiko@example.com", 5)
    before = _row(db, "aiko@example.com")
    blocked_until, failed_count = before.blocked_until, before.failed_count
    assert blocked_until == clock.now + timedelta(minutes=15)

    real_verify = auth_service.verify_password
    checked = []
    monkeypatch.setattr(auth_service, "verify_password", lambda *a: checked.append(a) or True)

    clock.advance(minutes=10)
    assert _login(client, "aiko@example.com", "wrong-password").status_code == 429
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 429
    assert checked == []  # the password is not checked during a block

    after = _row(db, "aiko@example.com")
    assert after.blocked_until == blocked_until
    assert after.failed_count == failed_count

    monkeypatch.setattr(auth_service, "verify_password", real_verify)
    clock.advance(minutes=5)  # 15 minutes after the block started
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 200


def test_unknown_emails_are_blocked_the_same_way(client, clock):
    _fail(client, "nobody@example.com", 5)
    response = _login(client, "nobody@example.com", "anything-at-all")
    assert response.status_code == 429
    assert response.json() == BLOCKED


def test_blocking_is_per_normalised_email(client, make_user, clock):
    make_user(email="aiko@example.com")
    _fail(client, "AIKO@example.com", 3)
    _fail(client, " aiko@example.com ", 2)
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 429


def test_blocking_one_email_does_not_affect_another(client, make_user, clock):
    make_user(email="aiko@example.com")
    make_user(email="ken@example.com")
    _fail(client, "aiko@example.com", 5)
    assert _login(client, "ken@example.com", PASSWORD).status_code == 200


def test_success_resets_the_count(client, make_user, db, clock):
    make_user(email="aiko@example.com")
    _fail(client, "aiko@example.com", 4)
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 200
    assert _row(db, "aiko@example.com") is None

    _fail(client, "aiko@example.com", 4)
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 200


def test_inactive_user_with_the_correct_password_counts_as_a_failure(client, make_user, db, clock):
    make_user(email="aiko@example.com", is_active=False)
    for _ in range(5):
        assert _login(client, "aiko@example.com", PASSWORD).status_code == 401
    assert _row(db, "aiko@example.com").failed_count == 5
    assert _login(client, "aiko@example.com", PASSWORD).status_code == 429
