"""Changing one's own password on "My Password" (US6-1 to US6-4; FR-015, FR-016;
contracts/api.md endpoint 4). The limit on wrong current passwords (US6-5, US6-6, added
2026-12-23) is tested in test_password_change_blocking.py.

Every test that counts a wrong current password or a failed login uses the clock fixture, so
the counted rows never depend on the PC's real time (2026-12-23, T069)."""

import pytest
from sqlalchemy import select

from app.models import ROLE_ADMINISTRATOR, ROLE_SALES_REP, LoginAttempt

PASSWORD = "correct-password"
NEW_PASSWORD = "brand-new-password"
TOO_SHORT = "Password must be at least 8 characters."
TOO_LONG = "Password must be at most 72 bytes (fewer if it has non-English characters)."
WRONG_CURRENT = {
    "error": {
        "code": "validation_error",
        "message": "Some fields are not valid.",
        "fields": {"current_password": "Current password is incorrect."},
    }
}


def _reload(db, user):
    # End the test session's transaction, so it sees what the requests committed.
    db.rollback()
    db.refresh(user)
    return user


def _login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def _change(client, headers, current, new):
    return client.put(
        "/api/me/password",
        json={"current_password": current, "new_password": new},
        headers=headers,
    )


@pytest.fixture
def user(make_user):
    return make_user(
        full_name="Ken Sato", email="ken@example.com", password=PASSWORD, role=ROLE_SALES_REP
    )


@pytest.fixture
def headers(user, auth_header):
    return auth_header(user)


# ---------------------------------------------------------------------------
# US6-1: correct current password -> changed, and the user stays logged in


def test_correct_current_password_changes_it_and_keeps_the_login(client, db, user, headers):
    response = _change(client, headers, PASSWORD, NEW_PASSWORD)

    assert response.status_code == 204
    assert response.content == b""
    # The same token still works (FR-016): token_version is unchanged.
    assert client.get("/api/me", headers=headers).status_code == 200
    assert _reload(db, user).token_version == 0


def test_works_for_an_administrator_too(client, make_user, auth_header):
    admin = make_user(email="aiko@example.com", role=ROLE_ADMINISTRATOR)
    headers = auth_header(admin)

    assert _change(client, headers, PASSWORD, NEW_PASSWORD).status_code == 204
    assert client.get("/api/me", headers=headers).status_code == 200


def test_other_logins_of_the_user_keep_working(client, user, headers):
    other_login = _login(client, user.email, PASSWORD).json()["access_token"]

    assert _change(client, headers, PASSWORD, NEW_PASSWORD).status_code == 204

    response = client.get("/api/me", headers={"Authorization": f"Bearer {other_login}"})
    assert response.status_code == 200


def test_passwords_are_not_trimmed(client, user, headers, clock):
    assert _change(client, headers, PASSWORD, "  spaced password  ").status_code == 204

    assert _login(client, user.email, "spaced password").status_code == 401
    assert _login(client, user.email, "  spaced password  ").status_code == 200


def test_current_password_is_not_trimmed(client, headers, clock):
    response = _change(client, headers, f" {PASSWORD} ", NEW_PASSWORD)

    assert response.status_code == 422
    assert response.json() == WRONG_CURRENT


# ---------------------------------------------------------------------------
# US6-2: wrong current password -> refused, nothing changed, not a failed login


def test_wrong_current_password_is_refused(client, db, user, headers, clock):
    before = user.password_hash

    response = _change(client, headers, "wrong-password", NEW_PASSWORD)

    assert response.status_code == 422
    assert response.json() == WRONG_CURRENT
    assert _reload(db, user).password_hash == before
    assert _login(client, user.email, PASSWORD).status_code == 200


def test_wrong_current_password_does_not_count_as_a_failed_login(client, db, user, headers, clock):
    # Changed 2026-12-23 (review fix (b), T065): the 6th try is now refused by the My Password
    # limit (test_password_change_blocking.py), but still never counts as a failed login.
    for _ in range(5):
        assert _change(client, headers, "wrong-password", NEW_PASSWORD).status_code == 422
    response = _change(client, headers, "wrong-password", NEW_PASSWORD)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "password_change_blocked"

    db.rollback()
    assert db.scalar(select(LoginAttempt).where(LoginAttempt.email == user.email)) is None
    # Still logged in, and logging in still works (no block).
    assert client.get("/api/me", headers=headers).status_code == 200
    assert _login(client, user.email, PASSWORD).status_code == 200


def test_wrong_current_password_leaves_an_existing_login_attempts_row_unchanged(
    client, db, user, headers, clock
):
    # Two real failed logins first.
    for _ in range(2):
        assert _login(client, user.email, "wrong-password").status_code == 401
    db.rollback()
    row = db.scalar(select(LoginAttempt).where(LoginAttempt.email == user.email))
    before = (row.failed_count, row.window_started_at, row.blocked_until)

    assert _change(client, headers, "wrong-password", NEW_PASSWORD).status_code == 422
    # A correct change does not clear the row either (only an administrator's set does).
    assert _change(client, headers, PASSWORD, NEW_PASSWORD).status_code == 204

    db.rollback()
    db.refresh(row)
    assert (row.failed_count, row.window_started_at, row.blocked_until) == before


# ---------------------------------------------------------------------------
# US6-3: invalid new password -> refused with the problem shown


@pytest.mark.parametrize(
    ("new_password", "message"),
    [
        ("short12", TOO_SHORT),  # 7 characters
        ("a" * 73, TOO_LONG),  # 73 bytes
        ("あ" * 25, TOO_LONG),  # 25 Japanese characters = 75 bytes
    ],
    ids=["7-characters", "73-bytes", "25-japanese-characters"],
)
def test_invalid_new_password_is_refused(client, db, user, headers, new_password, message):
    before = user.password_hash

    response = _change(client, headers, PASSWORD, new_password)

    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    assert body["fields"] == {"new_password": message}
    assert _reload(db, user).password_hash == before


@pytest.mark.parametrize(
    "new_password",
    ["exactly8", "a" * 72, "あ" * 24],  # 8 characters; 72 bytes; 24 Japanese = 72 bytes
    ids=["8-characters", "72-bytes", "24-japanese-characters"],
)
def test_new_password_at_the_limits_is_accepted(client, user, headers, new_password):
    assert _change(client, headers, PASSWORD, new_password).status_code == 204
    assert _login(client, user.email, new_password).status_code == 200


def test_missing_fields_are_refused(client, headers):
    response = client.put("/api/me/password", json={}, headers=headers)

    assert response.status_code == 422
    assert set(response.json()["error"]["fields"]) == {"current_password", "new_password"}


def test_no_password_appears_in_an_error_response(client, headers, clock):
    # Both the wrong-current-password and the too-short-new-password answers.
    for current, new in [("my-secret-current", NEW_PASSWORD), (PASSWORD, "tiny-pw")]:
        response = _change(client, headers, current, new)

        assert response.status_code == 422
        assert current not in response.text
        assert new not in response.text
        assert '"input"' not in response.text


# ---------------------------------------------------------------------------
# US6-4: afterwards only the new password logs in


def test_only_the_new_password_logs_in_afterwards(client, user, headers, clock):
    assert _change(client, headers, PASSWORD, NEW_PASSWORD).status_code == 204

    assert _login(client, user.email, PASSWORD).status_code == 401
    assert _login(client, user.email, NEW_PASSWORD).status_code == 200


def test_an_inactive_user_cannot_change_their_password(client, db, user, headers):
    user.is_active = False
    db.commit()

    response = _change(client, headers, PASSWORD, NEW_PASSWORD)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "session_ended"


def test_only_the_logged_in_users_password_changes(client, db, user, headers, make_user):
    other = make_user(email="other@example.com")
    user_hash, other_hash = user.password_hash, other.password_hash

    assert _change(client, headers, PASSWORD, NEW_PASSWORD).status_code == 204

    assert _reload(db, user).password_hash != user_hash
    assert _reload(db, other).password_hash == other_hash
