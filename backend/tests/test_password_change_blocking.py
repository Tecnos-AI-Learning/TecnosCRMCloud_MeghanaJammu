"""The limit on wrong current passwords on "My Password" (US6-5, US6-6; FR-016 note; Edge
Cases; contracts/api.md endpoint 4; research.md §18 (b); added 2026-12-23, T065).

5 wrong current passwords within a fixed 15-minute window block changing the own password
for 15 minutes (the LOGIN_* settings, defaults 5 / 15 / 15). Separate from login blocking in
both directions; the user stays logged in. Every test uses the clock fixture.
"""

from datetime import timedelta

import pytest

from app import security
from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    LoginAttempt,
    PasswordChangeAttempt,
    User,
)
from app.schemas.user import UserUpdate
from app.services import auth_service, password_change_throttle, user_service

PASSWORD = "correct-password"
NEW_PASSWORD = "brand-new-password"
BLOCKED = {
    "error": {
        "code": "password_change_blocked",
        "message": (
            "Too many wrong attempts. Changing your password is blocked for 15 minutes; "
            "please try again later."
        ),
    }
}
WRONG_CURRENT = {
    "error": {
        "code": "validation_error",
        "message": "Some fields are not valid.",
        "fields": {"current_password": "Current password is incorrect."},
    }
}


@pytest.fixture
def user(make_user):
    # With a correct manager, so an administrator can change the email.
    mari = make_user(email="mari@example.com", role=ROLE_SALES_MANAGER)
    return make_user(
        full_name="Ken Sato",
        email="ken@example.com",
        password=PASSWORD,
        role=ROLE_SALES_REP,
        manager=mari,
    )


@pytest.fixture
def headers(user, auth_header):
    return auth_header(user)


def _change(client, headers, current, new=NEW_PASSWORD):
    return client.put(
        "/api/me/password",
        json={"current_password": current, "new_password": new},
        headers=headers,
    )


def _wrong(client, headers, times):
    for _ in range(times):
        response = _change(client, headers, "wrong-password")
        assert response.status_code == 422
        assert response.json() == WRONG_CURRENT  # also on the try that reaches the limit


def _login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def _row(db, model, key):
    # End the test session's transaction, so it sees what the requests committed
    # (MySQL's REPEATABLE READ keeps showing the old snapshot otherwise).
    db.rollback()
    return db.get(model, key)


def _password_hash(db, user):
    db.rollback()
    db.refresh(user)
    return user.password_hash


# ---------------------------------------------------------------------------
# Tries at the same moment (the same two tests as for login, T064)


def test_parallel_wrong_current_passwords_are_all_counted_and_never_past_the_limit(
    client, db, user, headers, clock, at_once, barrier_before_password_check
):
    barrier_before_password_check(8)  # all 8 pass the first block check before any is counted

    results = at_once([lambda: _change(client, headers, "wrong-password")] * 8)

    errors = [r for r in results if isinstance(r, BaseException)]
    assert errors == []
    statuses = sorted(r.status_code for r in results)
    assert statuses == [422] * 5 + [429] * 3  # no 500, never more than the limit
    assert all(r.json() == BLOCKED for r in results if r.status_code == 429)
    row = _row(db, PasswordChangeAttempt, user.id)
    assert row.failed_count == 5
    assert row.blocked_until == clock.now + timedelta(minutes=15)


def test_correct_current_password_is_refused_if_blocked_while_it_is_checked(
    client, db, user, headers, clock, monkeypatch, TestSession
):
    user_id, before = user.id, user.password_hash
    _wrong(client, headers, 4)
    real_verify = auth_service.verify_password

    def verify_while_a_parallel_try_blocks_the_user(password, password_hash):
        # Another request counts the 5th wrong try while this password is being checked.
        with TestSession() as other:
            password_change_throttle.record_failure(other, user_id)
            other.commit()
        return real_verify(password, password_hash)

    monkeypatch.setattr(auth_service, "verify_password", verify_while_a_parallel_try_blocks_the_user)
    response = _change(client, headers, PASSWORD)

    assert response.status_code == 429
    assert response.json() == BLOCKED
    assert _password_hash(db, user) == before
    row = _row(db, PasswordChangeAttempt, user_id)  # kept, not cleared as after a change
    assert row.failed_count == 5
    assert row.blocked_until == clock.now + timedelta(minutes=15)


def test_a_correct_guess_blocked_while_it_is_checked_makes_no_new_hash(
    client, user, headers, clock, monkeypatch, TestSession
):
    # T069 (security review; research.md §18 (f) 1): the new hash is made only after the
    # locked re-check, so a correct guess during a block does no extra slow work.
    user_id = user.id
    _wrong(client, headers, 4)
    real_verify = auth_service.verify_password
    hashed = []

    def verify_while_a_parallel_try_blocks_the_user(password, password_hash):
        with TestSession() as other:
            password_change_throttle.record_failure(other, user_id)
            other.commit()
        return real_verify(password, password_hash)

    monkeypatch.setattr(auth_service, "verify_password", verify_while_a_parallel_try_blocks_the_user)
    monkeypatch.setattr(auth_service, "hash_password", lambda *a: hashed.append(a) or "never-used")

    assert _change(client, headers, PASSWORD).status_code == 429
    assert hashed == []


# ---------------------------------------------------------------------------
# The administrator's change wins over My Password (T069; FR-016 note; research.md §18 (f) 2)


def _set_password(session, user_id, admin_id):
    user_service.set_password(session, user_id, "set-by-admin")


def _change_email(session, user_id, admin_id):
    user_service.update_user(
        session, session.get(User, admin_id), user_id, UserUpdate(email="kenji@example.com")
    )


def _deactivate(session, user_id, admin_id):
    user_service.update_user(session, session.get(User, admin_id), user_id, UserUpdate(is_active=False))


@pytest.mark.parametrize(
    "admin_change",
    [_set_password, _change_email, _deactivate],
    ids=["set-password", "change-email", "deactivate"],
)
def test_an_administrators_change_while_the_correct_password_is_checked_wins(
    client, db, user, headers, make_user, clock, monkeypatch, TestSession, admin_change
):
    user_id = user.id
    admin_id = make_user(email="admin@example.com", role=ROLE_ADMINISTRATOR).id
    before = user.password_hash
    real_verify = auth_service.verify_password

    def verify_while_an_administrator_changes_the_user(password, password_hash):
        with TestSession() as other:
            admin_change(other, user_id, admin_id)  # commits
        return real_verify(password, password_hash)

    monkeypatch.setattr(auth_service, "verify_password", verify_while_an_administrator_changes_the_user)
    response = _change(client, headers, PASSWORD)

    assert response.status_code == 401
    assert response.json()["error"] == {
        "code": "session_ended",
        "message": "You have been logged out. Please log in again.",
    }
    assert _row(db, PasswordChangeAttempt, user_id) is None  # not counted
    monkeypatch.setattr(auth_service, "verify_password", real_verify)
    if admin_change is _set_password:
        # The administrator's password still works, the user's new one does not.
        assert _login(client, user.email, "set-by-admin").status_code == 200
        assert _login(client, user.email, NEW_PASSWORD).status_code == 401
    else:
        assert _password_hash(db, user) == before  # nothing of the user's change was saved


def test_a_change_in_another_window_while_the_password_is_checked_is_not_counted(
    client, db, user, headers, clock, monkeypatch, TestSession
):
    user_id = user.id
    real_verify = auth_service.verify_password

    def verify_while_another_window_changes_it(password, password_hash):
        with TestSession() as other:
            other.get(User, user_id).password_hash = security.hash_password("changed-elsewhere")
            other.commit()
        return real_verify(password, password_hash)

    monkeypatch.setattr(auth_service, "verify_password", verify_while_another_window_changes_it)
    response = _change(client, headers, PASSWORD)

    assert response.status_code == 422
    assert response.json() == WRONG_CURRENT
    assert _row(db, PasswordChangeAttempt, user_id) is None  # not counted
    monkeypatch.setattr(auth_service, "verify_password", real_verify)
    assert client.get("/api/me", headers=headers).status_code == 200  # still logged in
    assert _login(client, user.email, "changed-elsewhere").status_code == 200
    assert _login(client, user.email, NEW_PASSWORD).status_code == 401


# ---------------------------------------------------------------------------
# US6-5: the block, the window and the block end


def test_five_wrong_tries_block_even_the_correct_password(client, db, user, headers, clock):
    before = user.password_hash
    _wrong(client, headers, 5)

    response = _change(client, headers, PASSWORD)

    assert response.status_code == 429
    assert response.json() == BLOCKED
    assert _password_hash(db, user) == before


def test_four_wrong_tries_do_not_block(client, user, headers, clock):
    _wrong(client, headers, 4)
    assert _change(client, headers, PASSWORD).status_code == 204


def test_during_a_block_the_password_is_not_checked_and_tries_neither_count_nor_extend_it(
    client, db, user, headers, clock, monkeypatch
):
    _wrong(client, headers, 5)
    before = _row(db, PasswordChangeAttempt, user.id)
    expected = (before.failed_count, before.window_started_at, before.blocked_until)
    assert before.blocked_until == clock.now + timedelta(minutes=15)

    real_verify = auth_service.verify_password
    checked = []
    monkeypatch.setattr(auth_service, "verify_password", lambda *a: checked.append(a) or True)

    clock.advance(minutes=10)
    assert _change(client, headers, "wrong-password").status_code == 429
    assert _change(client, headers, PASSWORD).status_code == 429
    assert checked == []  # the password is not checked during a block

    after = _row(db, PasswordChangeAttempt, user.id)
    assert (after.failed_count, after.window_started_at, after.blocked_until) == expected

    monkeypatch.setattr(auth_service, "verify_password", real_verify)
    clock.advance(minutes=5)  # 15 minutes after the block started
    assert _change(client, headers, PASSWORD).status_code == 204


def test_changing_works_again_15_minutes_after_the_block_started(client, user, headers, clock):
    _wrong(client, headers, 5)

    clock.advance(minutes=14, seconds=59)
    assert _change(client, headers, PASSWORD).status_code == 429

    clock.advance(seconds=1)
    assert _change(client, headers, PASSWORD).status_code == 204


def test_the_window_is_fixed_from_the_first_wrong_try(client, db, user, headers, clock):
    _wrong(client, headers, 1)
    clock.advance(minutes=10)
    _wrong(client, headers, 3)  # 4 wrong tries in the window so far

    # 16 minutes after the first wrong try the window has passed: a new one starts.
    clock.advance(minutes=6)
    _wrong(client, headers, 1)
    row = _row(db, PasswordChangeAttempt, user.id)
    assert row.failed_count == 1
    assert row.window_started_at == clock.now
    assert row.blocked_until is None

    _wrong(client, headers, 3)  # 4 in the new window: still not blocked
    assert _change(client, headers, PASSWORD).status_code == 204


def test_the_user_stays_logged_in_while_blocked(client, user, headers, clock):
    _wrong(client, headers, 5)
    assert _change(client, headers, PASSWORD).status_code == 429

    assert client.get("/api/me", headers=headers).status_code == 200
    assert client.get("/api/accounts", headers=headers).status_code == 200


# ---------------------------------------------------------------------------
# Separate from login blocking, in both directions


def test_a_blocked_my_password_does_not_block_login(client, db, user, headers, clock):
    _wrong(client, headers, 5)
    assert _change(client, headers, PASSWORD).status_code == 429

    assert _login(client, user.email, PASSWORD).status_code == 200
    assert _row(db, LoginAttempt, user.email) is None  # no wrong try counted as a failed login


def test_a_blocked_login_does_not_block_my_password(client, db, user, headers, clock):
    for _ in range(5):
        assert _login(client, user.email, "wrong-password").status_code == 401
    assert _login(client, user.email, PASSWORD).status_code == 429

    # The user's existing login can still change the password.
    assert _change(client, headers, PASSWORD).status_code == 204
    assert _row(db, PasswordChangeAttempt, user.id) is None  # failed logins never count here


# ---------------------------------------------------------------------------
# Clearing: a successful change, an administrator (US6-6); other users; invalid new password


def test_a_successful_change_clears_the_count(client, db, user, headers, clock):
    _wrong(client, headers, 4)
    assert _change(client, headers, PASSWORD).status_code == 204
    assert _row(db, PasswordChangeAttempt, user.id) is None

    _wrong(client, headers, 4)  # a fresh count: 4 more do not block
    assert _change(client, headers, NEW_PASSWORD, "another-new-password").status_code == 204


def test_an_administrators_new_password_lifts_the_block(
    client, db, user, headers, make_user, auth_header, clock
):
    admin_headers = auth_header(make_user(email="admin@example.com", role=ROLE_ADMINISTRATOR))
    _wrong(client, headers, 5)
    assert _change(client, headers, PASSWORD).status_code == 429

    response = client.put(
        f"/api/users/{user.id}/password", json={"new_password": "set-by-admin"}, headers=admin_headers
    )
    assert response.status_code == 204
    assert _row(db, PasswordChangeAttempt, user.id) is None

    # The user is logged out, logs in with the new password and can change it again.
    assert client.get("/api/me", headers=headers).json()["error"]["code"] == "session_ended"
    token = _login(client, user.email, "set-by-admin").json()["access_token"]
    new_headers = {"Authorization": f"Bearer {token}"}
    assert _change(client, new_headers, "set-by-admin").status_code == 204


def test_email_change_and_deactivation_leave_the_row_unchanged(
    client, db, user, headers, make_user, auth_header, clock
):
    admin_headers = auth_header(make_user(email="admin@example.com", role=ROLE_ADMINISTRATOR))
    _wrong(client, headers, 5)
    before = _row(db, PasswordChangeAttempt, user.id)
    expected = (before.failed_count, before.window_started_at, before.blocked_until)

    for body in ({"email": "kenji@example.com"}, {"is_active": False}, {"is_active": True}):
        assert client.patch(f"/api/users/{user.id}", json=body, headers=admin_headers).status_code == 200
        row = _row(db, PasswordChangeAttempt, user.id)
        assert (row.failed_count, row.window_started_at, row.blocked_until) == expected


def test_other_users_are_not_affected(client, db, user, headers, make_user, auth_header, clock):
    other = make_user(email="aiko@example.com", password=PASSWORD)
    _wrong(client, headers, 5)
    assert _change(client, headers, PASSWORD).status_code == 429

    assert _change(client, auth_header(other), PASSWORD).status_code == 204
    assert _row(db, PasswordChangeAttempt, other.id) is None


def test_an_invalid_new_password_does_not_count(client, db, user, headers, clock):
    for _ in range(6):
        response = _change(client, headers, "wrong-password", "short12")
        assert response.status_code == 422
        assert set(response.json()["error"]["fields"]) == {"new_password"}

    assert _row(db, PasswordChangeAttempt, user.id) is None
    assert _change(client, headers, PASSWORD).status_code == 204
