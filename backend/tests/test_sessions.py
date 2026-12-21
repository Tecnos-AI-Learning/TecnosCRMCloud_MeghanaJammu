"""Login tokens (US1-8; research.md §1, §2). US5 adds the admin-change cases here."""

from datetime import timedelta

import jwt

from app import security
from app.config import get_settings

NOT_AUTHENTICATED = {"error": {"code": "not_authenticated", "message": "Please log in."}}
SESSION_EXPIRED = {
    "error": {"code": "session_expired", "message": "Your session has expired. Please log in again."}
}
SESSION_ENDED = {
    "error": {"code": "session_ended", "message": "You have been logged out. Please log in again."}
}


def _me(client, headers=None):
    return client.get("/api/me", headers=headers or {})


def test_me_works_with_a_valid_token(client, make_user, auth_header, clock):
    user = make_user(full_name="Aiko Tanaka", email="aiko@example.com")
    response = _me(client, auth_header(user))
    assert response.status_code == 200
    assert response.json() == {
        "id": user.id,
        "full_name": "Aiko Tanaka",
        "email": "aiko@example.com",
        "user_type": "standard",
        "is_active": True,
        "created_at": "2026-12-21T09:00:00Z",
        "updated_at": "2026-12-21T09:00:00Z",
    }


def test_login_token_works_with_me(client, make_user, clock):
    user = make_user(email="aiko@example.com")
    token = client.post(
        "/api/auth/login", json={"email": "aiko@example.com", "password": "correct-password"}
    ).json()["access_token"]
    assert _me(client, {"Authorization": f"Bearer {token}"}).json()["id"] == user.id


def test_token_still_works_just_before_8_hours(client, make_user, auth_header, clock):
    headers = auth_header(make_user())
    clock.advance(hours=7, minutes=59)
    assert _me(client, headers).status_code == 200


def test_token_older_than_8_hours_gives_session_expired(client, make_user, auth_header, clock):
    headers = auth_header(make_user())
    clock.advance(hours=8)
    response = _me(client, headers)
    assert response.status_code == 401
    assert response.json() == SESSION_EXPIRED


def test_using_the_app_does_not_extend_the_login(client, make_user, auth_header, clock):
    headers = auth_header(make_user())
    for _ in range(4):
        clock.advance(hours=2)
        _me(client, headers)
    assert _me(client, headers).json() == SESSION_EXPIRED


def test_token_with_a_wrong_token_version_gives_session_ended(client, make_user, auth_header, db):
    user = make_user()
    headers = auth_header(user)
    user.token_version += 1
    db.commit()
    response = _me(client, headers)
    assert response.status_code == 401
    assert response.json() == SESSION_ENDED


def test_token_of_an_inactive_user_gives_session_ended(client, make_user, auth_header, db):
    user = make_user()
    headers = auth_header(user)
    user.is_active = False
    db.commit()
    assert _me(client, headers).json() == SESSION_ENDED


def test_no_token_gives_not_authenticated(client):
    response = _me(client)
    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED


def test_broken_token_gives_not_authenticated(client):
    assert _me(client, {"Authorization": "Bearer not-a-token"}).json() == NOT_AUTHENTICATED
    assert _me(client, {"Authorization": "Basic abc"}).json() == NOT_AUTHENTICATED


def test_token_signed_with_another_secret_gives_not_authenticated(client, make_user, clock):
    user = make_user()
    now = clock.now
    forged = jwt.encode(
        {
            "sub": str(user.id),
            "tv": 0,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=8)).timestamp()),
        },
        "another-secret-that-is-at-least-32-characters-long",
        algorithm=security.JWT_ALGORITHM,
    )
    assert _me(client, {"Authorization": f"Bearer {forged}"}).json() == NOT_AUTHENTICATED


def test_token_without_a_version_claim_gives_not_authenticated(client, make_user, clock):
    user = make_user()
    now = clock.now
    token = jwt.encode(
        {"sub": str(user.id), "iat": int(now.timestamp()), "exp": int((now + timedelta(hours=1)).timestamp())},
        get_settings().jwt_secret,
        algorithm=security.JWT_ALGORITHM,
    )
    assert _me(client, {"Authorization": f"Bearer {token}"}).json() == NOT_AUTHENTICATED
