"""Login tokens (US1-8; research.md §1, §2) and the administrator changes that end them
(US5-6 to US5-9, US5-13; FR-025; data-model.md State changes)."""

from datetime import timedelta

import jwt
import pytest

from app import security
from app.config import get_settings
from app.models import ROLE_ADMINISTRATOR, ROLE_SALES_MANAGER, ROLE_SALES_REP, User
from app.schemas.user import UserUpdate
from app.services import auth_service, user_service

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
    mari = make_user(full_name="Mari Abe", role=ROLE_SALES_MANAGER)
    user = make_user(
        full_name="Aiko Tanaka", email="aiko@example.com", role=ROLE_SALES_REP, manager=mari
    )
    response = _me(client, auth_header(user))
    assert response.status_code == 200
    assert response.json() == {
        "id": user.id,
        "full_name": "Aiko Tanaka",
        "email": "aiko@example.com",
        "role": "Sales Rep",
        "manager": {"id": mari.id, "full_name": "Mari Abe"},
        "is_active": True,
        "created_at": "2026-12-21T09:00:00Z",
        "updated_at": "2026-12-21T09:00:00Z",
        "allowed": {
            "manage_users": False,
            "create": {"lead": True, "account": True, "contact": True, "opportunity": True},
        },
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


# ---------------------------------------------------------------------------
# Administrator changes on the Users pages (US5-6 to US5-9, US5-13; FR-025)

PASSWORD = "correct-password"


def _reload(db, user):
    # See what the requests committed (MySQL REPEATABLE READ keeps the old snapshot).
    db.rollback()
    db.refresh(user)
    return user


def _login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def _admin_and_user(make_user, auth_header):
    admin = make_user(full_name="Aiko Tanaka", email="aiko@example.com", role=ROLE_ADMINISTRATOR)
    mari = make_user(full_name="Mari Abe", email="mari@example.com", role=ROLE_SALES_MANAGER)
    ken = make_user(
        full_name="Ken Sato", email="ken@example.com", role=ROLE_SALES_REP, manager=mari
    )
    return auth_header(admin), ken, auth_header(ken)


def test_email_change_ends_the_users_logins(client, make_user, auth_header, db):
    admin_headers, ken, ken_headers = _admin_and_user(make_user, auth_header)

    response = client.patch(
        f"/api/users/{ken.id}", json={"email": "kenji@example.com"}, headers=admin_headers
    )
    assert response.status_code == 200

    assert _me(client, ken_headers).json() == SESSION_ENDED
    assert _reload(db, ken).token_version == 1
    assert _login(client, "ken@example.com", PASSWORD).status_code == 401
    assert _login(client, "kenji@example.com", PASSWORD).status_code == 200


def test_password_set_ends_the_users_logins(client, make_user, auth_header, db):
    admin_headers, ken, ken_headers = _admin_and_user(make_user, auth_header)

    response = client.put(
        f"/api/users/{ken.id}/password", json={"new_password": "brand-new-pass"}, headers=admin_headers
    )
    assert response.status_code == 204

    assert _me(client, ken_headers).json() == SESSION_ENDED
    assert _reload(db, ken).token_version == 1
    assert _login(client, "ken@example.com", "brand-new-pass").status_code == 200


def test_deactivation_ends_the_users_logins(client, make_user, auth_header, db):
    admin_headers, ken, ken_headers = _admin_and_user(make_user, auth_header)

    client.patch(f"/api/users/{ken.id}", json={"is_active": False}, headers=admin_headers)

    assert _me(client, ken_headers).json() == SESSION_ENDED
    assert _reload(db, ken).token_version == 1


def test_email_change_and_deactivation_together_raise_the_version_once(
    client, make_user, auth_header, db
):
    admin_headers, ken, _ = _admin_and_user(make_user, auth_header)
    client.patch(
        f"/api/users/{ken.id}",
        json={"email": "kenji@example.com", "is_active": False},
        headers=admin_headers,
    )
    assert _reload(db, ken).token_version == 1


def test_reactivation_does_not_bring_old_logins_back(client, make_user, auth_header, db):
    admin_headers, ken, ken_headers = _admin_and_user(make_user, auth_header)
    client.patch(f"/api/users/{ken.id}", json={"is_active": False}, headers=admin_headers)

    response = client.patch(f"/api/users/{ken.id}", json={"is_active": True}, headers=admin_headers)
    assert response.status_code == 200

    assert _reload(db, ken).token_version == 1  # reactivation leaves it unchanged
    assert _me(client, ken_headers).json() == SESSION_ENDED
    token = _login(client, "ken@example.com", PASSWORD).json()["access_token"]
    assert _me(client, {"Authorization": f"Bearer {token}"}).status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {"full_name": "Kenji Sato"},
        {"role": ROLE_ADMINISTRATOR},
        {"email": "KEN@Example.com"},  # the same email in another letter case: no change
        {"is_active": True},  # already active
        {},
    ],
    ids=["name", "role", "same email", "already active", "nothing"],
)
def test_changes_that_keep_the_users_logins(client, make_user, auth_header, db, body):
    admin_headers, ken, ken_headers = _admin_and_user(make_user, auth_header)

    assert client.patch(f"/api/users/{ken.id}", json=body, headers=admin_headers).status_code == 200

    assert _me(client, ken_headers).status_code == 200
    assert _reload(db, ken).token_version == 0


def test_deactivating_an_inactive_user_again_does_not_raise_the_version(
    client, make_user, auth_header, db
):
    admin_headers, _, _ = _admin_and_user(make_user, auth_header)
    yui = make_user(role=ROLE_SALES_REP, is_active=False, token_version=3)
    client.patch(f"/api/users/{yui.id}", json={"is_active": False}, headers=admin_headers)
    assert _reload(db, yui).token_version == 3


def test_administrator_setting_their_own_password_ends_their_own_login(
    client, make_user, auth_header, db
):
    admin = make_user(email="aiko@example.com", role=ROLE_ADMINISTRATOR)
    headers = auth_header(admin)

    response = client.put(
        f"/api/users/{admin.id}/password", json={"new_password": "brand-new-pass"}, headers=headers
    )
    assert response.status_code == 204  # still a success

    assert _me(client, headers).json() == SESSION_ENDED
    assert _reload(db, admin).token_version == 1
    assert _login(client, "aiko@example.com", "brand-new-pass").status_code == 200


def test_administrator_changing_their_own_email_ends_their_own_login(
    client, make_user, auth_header, db
):
    admin = make_user(email="aiko@example.com", role=ROLE_ADMINISTRATOR)
    headers = auth_header(admin)

    response = client.patch(
        f"/api/users/{admin.id}", json={"email": "aiko.t@example.com"}, headers=headers
    )
    assert response.status_code == 200  # still a success
    assert response.json()["email"] == "aiko.t@example.com"

    assert _me(client, headers).json() == SESSION_ENDED
    assert _login(client, "aiko.t@example.com", PASSWORD).status_code == 200


def test_administrator_changing_their_own_name_stays_logged_in(client, make_user, auth_header):
    admin = make_user(role=ROLE_ADMINISTRATOR)
    headers = auth_header(admin)
    client.patch(f"/api/users/{admin.id}", json={"full_name": "New Name"}, headers=headers)
    assert _me(client, headers).json()["full_name"] == "New Name"


# ---------------------------------------------------------------------------
# An administrator's change during a login with the old password (005 T081; research.md §18 F4, (i) A)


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
def test_a_login_during_an_administrators_change_has_already_ended(
    client, db, make_user, monkeypatch, TestSession, admin_change
):
    admin_id = make_user(email="aiko@example.com", role=ROLE_ADMINISTRATOR).id
    ken = make_user(email="ken@example.com")
    ken_id = ken.id
    real_verify = auth_service.verify_password

    def verify_while_an_administrator_changes_the_user(password, password_hash):
        with TestSession() as other:
            admin_change(other, ken_id, admin_id)  # commits
        return real_verify(password, password_hash)

    monkeypatch.setattr(auth_service, "verify_password", verify_while_an_administrator_changes_the_user)
    response = _login(client, "ken@example.com", PASSWORD)

    assert response.status_code == 200  # the old password was right when it was read (F4)
    assert _reload(db, ken).token_version == 1
    login_headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    me = _me(client, login_headers)
    assert (me.status_code, me.json()) == (401, SESSION_ENDED)

    if admin_change is _deactivate:
        # An inactive user is refused with any token. Only the reactivation shows that this login
        # has really ended.
        with TestSession() as other:
            aiko = other.get(User, admin_id)
            user_service.update_user(other, aiko, ken_id, UserUpdate(is_active=True))
        me = _me(client, login_headers)
        assert (me.status_code, me.json()) == (401, SESSION_ENDED)
