"""Login (US1-1, US1-2, US1-3, US1-10; FR-001, FR-002)."""

import pytest

from app.models import ROLE_ADMINISTRATOR, LoginAttempt
from app.security import DUMMY_PASSWORD_HASH
from app.services import auth_service

PASSWORD = "correct-password"
INVALID_CREDENTIALS = {
    "error": {"code": "invalid_credentials", "message": "Email or password is incorrect."}
}


def _login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_correct_login_returns_token_expiry_and_user(client, make_user, clock):
    user = make_user(full_name="Aiko Tanaka", email="aiko@example.com", role=ROLE_ADMINISTRATOR)

    response = _login(client, "aiko@example.com", PASSWORD)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "token_type", "expires_at", "user"}
    assert body["token_type"] == "bearer"
    assert body["expires_at"] == "2026-12-21T17:00:00Z"  # login time + 8 hours
    assert body["user"] == {
        "id": user.id,
        "full_name": "Aiko Tanaka",
        "email": "aiko@example.com",
        "role": "Administrator",
        "manager": None,
        "is_active": True,
        "created_at": "2026-12-21T09:00:00Z",
        "updated_at": "2026-12-21T09:00:00Z",
        "allowed": {
            "manage_users": True,
            "create": {"lead": True, "account": True, "contact": True, "opportunity": True},
        },
    }
    # The token works.
    me = client.get("/api/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["id"] == user.id


def test_response_never_contains_password_hash_or_token_version(client, make_user):
    make_user(email="aiko@example.com")
    text = _login(client, "aiko@example.com", PASSWORD).text
    assert "password" not in text
    assert "token_version" not in text
    assert "$2b$" not in text


def test_wrong_password_gives_the_standard_message(client, make_user):
    make_user(email="aiko@example.com")
    response = _login(client, "aiko@example.com", "wrong-password")
    assert response.status_code == 401
    assert response.json() == INVALID_CREDENTIALS


def test_unknown_email_gives_exactly_the_same_message(client, make_user):
    make_user(email="aiko@example.com")
    wrong_password = _login(client, "aiko@example.com", "wrong-password")
    unknown_email = _login(client, "nobody@example.com", "wrong-password")
    assert unknown_email.status_code == wrong_password.status_code == 401
    assert unknown_email.json() == wrong_password.json() == INVALID_CREDENTIALS


def test_inactive_user_with_correct_password_gives_the_same_message(client, make_user):
    make_user(email="aiko@example.com", is_active=False)
    response = _login(client, "aiko@example.com", PASSWORD)
    assert response.status_code == 401
    assert response.json() == INVALID_CREDENTIALS


@pytest.mark.parametrize("typed", ["AIKO@Example.COM", "  aiko@example.com  ", " Aiko@EXAMPLE.com"])
def test_email_is_matched_case_insensitively_and_trimmed(client, make_user, typed):
    make_user(email="aiko@example.com")
    assert _login(client, typed, PASSWORD).status_code == 200


def test_password_is_never_trimmed(client, make_user):
    make_user(email="aiko@example.com", password=" spaced pass ")
    assert _login(client, "aiko@example.com", "spaced pass").status_code == 401
    assert _login(client, "aiko@example.com", " spaced pass ").status_code == 200


def test_password_case_matters(client, make_user):
    make_user(email="aiko@example.com")
    assert _login(client, "aiko@example.com", PASSWORD.upper()).status_code == 401


def test_very_long_password_is_a_normal_failure(client, make_user):
    make_user(email="aiko@example.com")
    response = _login(client, "aiko@example.com", "x" * 200)
    assert response.status_code == 401
    assert response.json() == INVALID_CREDENTIALS


TOO_LONG_EMAIL = {
    "error": {
        "code": "validation_error",
        "message": "Some fields are not valid.",
        "fields": {"email": "String should have at most 254 characters"},
    }
}


def test_too_long_email_is_refused(client, db, clock):
    response = _login(client, "a" * 255, PASSWORD)
    assert response.status_code == 422
    assert response.json() == TOO_LONG_EMAIL


def test_email_too_long_only_after_lower_casing_is_refused_the_same_way(client, db, clock):
    # 2026-12-23, T069 (research.md §18 (f) 6): "İ".lower() is two characters, so 254 of
    # them become 508 after normalize_email. Refused like a too long email, never a 500,
    # and not counted.
    email = "İ" * 254
    assert len(email) == 254
    response = _login(client, email, PASSWORD)

    assert response.status_code == 422
    assert response.json() == TOO_LONG_EMAIL
    db.rollback()
    assert db.query(LoginAttempt).count() == 0


def test_unknown_email_still_runs_one_password_check_against_the_dummy_hash(
    client, make_user, monkeypatch
):
    real_verify = auth_service.verify_password
    calls = []

    def spy(password, password_hash):
        calls.append(password_hash)
        return real_verify(password, password_hash)

    monkeypatch.setattr(auth_service, "verify_password", spy)

    _login(client, "nobody@example.com", "any-password")
    assert calls == [DUMMY_PASSWORD_HASH]

    calls.clear()
    user = make_user(email="aiko@example.com", is_active=False)
    _login(client, "aiko@example.com", PASSWORD)
    assert calls == [user.password_hash]  # inactive users are checked too, once
