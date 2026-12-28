"""Login blocking per email (US1-4, US1-5, US1-10, US1-11; FR-003; research.md §5).

At the end (2026-12-23, review fix (a), T064; research.md §18 (a)): failures at the same
moment, and the locked re-check after the password check.
"""

from datetime import timedelta

from app.models import ROLE_ADMINISTRATOR, ROLE_SALES_MANAGER, ROLE_SALES_REP, LoginAttempt
from app.services import auth_service, login_throttle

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


# ---------------------------------------------------------------------------
# Administrator changes (US1-6, US5-14; research.md §5 rule 5)


def _admin_headers(make_user, auth_header):
    return auth_header(make_user(email="admin@example.com", role=ROLE_ADMINISTRATOR))


def _sales_rep(make_user):
    """Ken, a Sales Rep with a correct manager, so an administrator can save the details."""
    mari = make_user(email="mari@example.com", role=ROLE_SALES_MANAGER)
    return make_user(email="ken@example.com", role=ROLE_SALES_REP, manager=mari)


def test_admin_setting_a_password_lifts_the_block(client, make_user, auth_header, db, clock):
    ken = _sales_rep(make_user)
    headers = _admin_headers(make_user, auth_header)
    _fail(client, "ken@example.com", 5)
    assert _login(client, "ken@example.com", PASSWORD).status_code == 429

    response = client.put(
        f"/api/users/{ken.id}/password", json={"new_password": "brand-new-pass"}, headers=headers
    )
    assert response.status_code == 204

    assert _row(db, "ken@example.com") is None
    assert _login(client, "ken@example.com", "brand-new-pass").status_code == 200


def test_admin_setting_a_password_clears_failed_attempts(client, make_user, auth_header, db, clock):
    ken = _sales_rep(make_user)
    headers = _admin_headers(make_user, auth_header)
    _fail(client, "ken@example.com", 4)

    client.put(f"/api/users/{ken.id}/password", json={"new_password": "brand-new-pass"}, headers=headers)

    assert _row(db, "ken@example.com") is None
    _fail(client, "ken@example.com", 4)  # a fresh count: 4 more do not block
    assert _login(client, "ken@example.com", "brand-new-pass").status_code == 200


def test_email_change_clears_the_old_emails_row(client, make_user, auth_header, db, clock):
    ken = _sales_rep(make_user)
    headers = _admin_headers(make_user, auth_header)
    _fail(client, "ken@example.com", 5)
    _fail(client, "kenji@example.com", 2)  # failures already on the new email stay

    response = client.patch(
        f"/api/users/{ken.id}", json={"email": "kenji@example.com"}, headers=headers
    )
    assert response.status_code == 200

    assert _row(db, "ken@example.com") is None
    assert _row(db, "kenji@example.com").failed_count == 2
    assert _login(client, "kenji@example.com", PASSWORD).status_code == 200


def test_deactivation_and_reactivation_leave_the_row_unchanged(
    client, make_user, auth_header, db, clock
):
    ken = _sales_rep(make_user)
    headers = _admin_headers(make_user, auth_header)
    _fail(client, "ken@example.com", 5)
    before = _row(db, "ken@example.com")
    expected = (before.failed_count, before.window_started_at, before.blocked_until)

    for is_active in (False, True):
        client.patch(f"/api/users/{ken.id}", json={"is_active": is_active}, headers=headers)
        row = _row(db, "ken@example.com")
        assert (row.failed_count, row.window_started_at, row.blocked_until) == expected

    assert _login(client, "ken@example.com", PASSWORD).status_code == 429


# ---------------------------------------------------------------------------
# Failures at the same moment (review fix (a), T064; research.md §18 (a))


def test_parallel_wrong_passwords_are_all_counted_and_never_past_the_limit(
    client, make_user, db, clock, at_once, barrier_before_password_check
):
    # A new email: no login_attempts row yet, so all 8 would insert the first row.
    make_user(email="aiko@example.com")
    barrier_before_password_check(8)  # all 8 pass the first block check before any is counted

    results = at_once([lambda: _login(client, "aiko@example.com", "wrong-password")] * 8)

    errors = [r for r in results if isinstance(r, BaseException)]
    assert errors == []
    statuses = sorted(r.status_code for r in results)
    assert statuses == [401] * 5 + [429] * 3  # no 500, never more than the limit
    assert all(r.json() == BLOCKED for r in results if r.status_code == 429)
    row = _row(db, "aiko@example.com")
    assert row.failed_count == 5
    assert row.blocked_until == clock.now + timedelta(minutes=15)


def test_correct_password_is_refused_if_the_email_is_blocked_while_it_is_checked(
    client, make_user, db, clock, monkeypatch, TestSession
):
    make_user(email="aiko@example.com")
    _fail(client, "aiko@example.com", 4)
    real_verify = auth_service.verify_password

    def verify_while_a_parallel_guess_blocks_the_email(password, password_hash):
        # Another request counts the 5th failure while this password is being checked.
        with TestSession() as other:
            login_throttle.record_failure(other, "aiko@example.com")
            other.commit()
        return real_verify(password, password_hash)

    monkeypatch.setattr(auth_service, "verify_password", verify_while_a_parallel_guess_blocks_the_email)
    response = _login(client, "aiko@example.com", PASSWORD)

    assert response.status_code == 429
    assert response.json() == BLOCKED
    row = _row(db, "aiko@example.com")  # kept, not cleared as after a successful login
    assert row.failed_count == 5
    assert row.blocked_until == clock.now + timedelta(minutes=15)
