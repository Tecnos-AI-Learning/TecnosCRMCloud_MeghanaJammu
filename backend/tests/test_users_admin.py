"""User management by administrators (US5-1 to US5-5, US5-10 to US5-12, US4-6;
FR-009 to FR-013, FR-015, FR-028; contracts/api.md endpoints 5 to 9).

005: the roles and managers themselves are in test_user_roles.py, user changes at the same moment
in test_user_concurrency.py. Every test here names the role of each user.

Ending logins (US5-6 to US5-9, US5-13) is in test_sessions.py; login_attempts rows
(US1-6, US5-14) are in test_login_blocking.py.
"""

import pytest
from sqlalchemy import event

from app.errors import AppError
from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    User,
)
from app.schemas.user import UserUpdate
from app.services import user_service

PASSWORD = "correct-password"
FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
EMAIL_TAKEN = {
    "error": {"code": "email_taken", "message": "This email is already used by another user."}
}
CANNOT_REMOVE_OWN_ACCESS = {
    "error": {
        "code": "cannot_remove_own_access",
        "message": "Administrators cannot remove their own access.",
    }
}
LAST_ADMIN = {
    "error": {"code": "last_admin", "message": "At least one active administrator must remain."}
}
TOO_SHORT = "Password must be at least 8 characters."
TOO_LONG = "Password must be at most 72 bytes (fewer if it has non-English characters)."


def _reload(db, user):
    # End the test session's transaction, so it sees what the requests committed
    # (MySQL's REPEATABLE READ keeps showing the old snapshot otherwise).
    db.rollback()
    db.refresh(user)
    return user


def _new_user_body(manager=None, **overrides):
    """A new Sales Rep with this manager; without one the role must be another one."""
    body = {
        "full_name": "Ken Sato",
        "email": "ken@example.com",
        "password": "starting-password",
        "role": ROLE_SALES_REP,
    }
    if manager is not None:
        body["manager_id"] = manager.id
    body.update(overrides)
    return body


def _login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


@pytest.fixture
def admin(make_user):
    return make_user(full_name="Aiko Tanaka", email="aiko@example.com", role=ROLE_ADMINISTRATOR)


@pytest.fixture
def mari(make_user):
    """An active Sales Manager, the correct manager for a Sales Rep."""
    return make_user(full_name="Mari Abe", email="mari@example.com", role=ROLE_SALES_MANAGER)


@pytest.fixture
def ken(make_user, mari):
    return make_user(
        full_name="Ken Sato", email="ken@example.com", role=ROLE_SALES_REP, manager=mari
    )


@pytest.fixture
def admin_headers(admin, auth_header):
    return auth_header(admin)


# ---------------------------------------------------------------------------
# List and view (US5-1)


def test_list_shows_every_user_sorted_by_full_name(client, admin, admin_headers, make_user, clock):
    make_user(full_name="Yui Mori", email="yui@example.com", role=ROLE_SALES_REP, is_active=False)
    make_user(full_name="Ben Abe", email="ben@example.com", role=ROLE_SALES_REP)

    response = client.get("/api/users", headers=admin_headers)

    assert response.status_code == 200
    users = response.json()
    assert [u["full_name"] for u in users] == ["Aiko Tanaka", "Ben Abe", "Yui Mori"]
    assert [(u["role"], u["is_active"]) for u in users] == [
        ("Administrator", True),
        ("Sales Rep", True),
        ("Sales Rep", False),
    ]
    assert set(users[0]) == {
        "id", "full_name", "email", "role", "manager", "is_active", "created_at", "updated_at"
    }


def test_responses_never_contain_the_password_hash_or_token_version(
    client, admin, admin_headers
):
    text = client.get("/api/users", headers=admin_headers).text
    text += client.get(f"/api/users/{admin.id}", headers=admin_headers).text
    assert "password" not in text
    assert "token_version" not in text
    assert admin.password_hash not in text


def test_get_one_user(client, admin, admin_headers, ken):
    response = client.get(f"/api/users/{ken.id}", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "ken@example.com"


def test_unknown_user_id_gives_not_found(client, admin_headers):
    assert client.get("/api/users/999999", headers=admin_headers).json() == NOT_FOUND
    response = client.patch("/api/users/999999", json={"full_name": "X"}, headers=admin_headers)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    response = client.put(
        "/api/users/999999/password", json={"new_password": "new-password"}, headers=admin_headers
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND


# ---------------------------------------------------------------------------
# Create (US5-2, US5-3, US5-4)


def test_create_user_who_can_then_log_in(client, admin_headers, mari, clock):
    response = client.post("/api/users", json=_new_user_body(mari), headers=admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["full_name"] == "Ken Sato"
    assert body["email"] == "ken@example.com"
    assert body["role"] == "Sales Rep"
    assert body["is_active"] is True
    assert "password" not in response.text

    listed = client.get("/api/users", headers=admin_headers).json()
    assert any(u["id"] == body["id"] and u["is_active"] for u in listed)
    assert _login(client, "ken@example.com", "starting-password").status_code == 200


def test_create_an_administrator(client, admin_headers):
    response = client.post(
        "/api/users", json=_new_user_body(role=ROLE_ADMINISTRATOR), headers=admin_headers
    )
    assert response.status_code == 201
    assert response.json()["role"] == "Administrator"


def test_create_trims_the_name_and_normalises_the_email(client, admin_headers, mari):
    response = client.post(
        "/api/users",
        json=_new_user_body(mari, full_name="  Ken Sato  ", email="  Ken@Example.COM "),
        headers=admin_headers,
    )
    assert response.status_code == 201
    assert response.json()["full_name"] == "Ken Sato"
    assert response.json()["email"] == "ken@example.com"


def test_create_does_not_trim_the_password(client, admin_headers, mari):
    client.post(
        "/api/users", json=_new_user_body(mari, password="  spaced-pass  "), headers=admin_headers
    )
    assert _login(client, "ken@example.com", "  spaced-pass  ").status_code == 200
    assert _login(client, "ken@example.com", "spaced-pass").status_code == 401


def test_create_with_an_email_used_in_another_letter_case_is_refused(
    client, admin_headers, make_user, mari, db
):
    make_user(email="a@example.com", role=ROLE_CEO)
    response = client.post(
        "/api/users", json=_new_user_body(mari, email="A@Example.com"), headers=admin_headers
    )
    assert response.status_code == 409
    assert response.json() == EMAIL_TAKEN
    db.rollback()
    assert db.query(User).filter(User.full_name == "Ken Sato").count() == 0


def test_database_unique_error_also_gives_email_taken(
    client, admin_headers, make_user, mari, monkeypatch
):
    # Two saves of the same email at the same moment: the first check passes for both,
    # and the database's unique index refuses the second. That must be 409, not 500.
    make_user(email="a@example.com", role=ROLE_CEO)
    monkeypatch.setattr(user_service, "_email_in_use", lambda *args, **kwargs: False)

    response = client.post(
        "/api/users", json=_new_user_body(mari, email="a@example.com"), headers=admin_headers
    )
    assert response.status_code == 409
    assert response.json() == EMAIL_TAKEN


def test_create_with_missing_fields_shows_each_field(client, admin_headers):
    response = client.post("/api/users", json={}, headers=admin_headers)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["message"] == "Some fields are not valid."
    assert error["fields"] == {
        "full_name": "This field is required.",
        "email": "This field is required.",
        "password": "This field is required.",
        "role": "Choose a role.",
    }


@pytest.mark.parametrize(
    ("overrides", "field", "message"),
    [
        ({"full_name": "   "}, "full_name", "Full name must be 1 to 100 characters."),
        ({"full_name": "x" * 101}, "full_name", "Full name must be 1 to 100 characters."),
        ({"email": "not-an-email"}, "email", "Enter a valid email address."),
        ({"email": "   "}, "email", "Enter a valid email address."),
        ({"role": "owner"}, "role", "Choose a role."),
        ({"password": "seven77"}, "password", TOO_SHORT),
        ({"password": "x" * 73}, "password", TOO_LONG),
        # 25 Japanese characters are 75 bytes in UTF-8 (FR-015).
        ({"password": "パ" * 25}, "password", TOO_LONG),
    ],
    ids=[
        "blank name", "long name", "bad email", "blank email", "bad role",
        "7 characters", "73 bytes", "25 Japanese characters",
    ],
)
def test_create_refuses_invalid_fields(
    client, admin_headers, mari, db, overrides, field, message
):
    body = _new_user_body(mari, **overrides)
    response = client.post("/api/users", json=body, headers=admin_headers)

    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {field: message}
    # The value that was sent never comes back (e.g. a password).
    assert body[field].strip() == "" or body[field] not in response.text
    db.rollback()
    assert db.query(User).count() == 2  # only the administrator and Mari


@pytest.mark.parametrize(
    "password",
    ["exactly8", "x" * 72, "パ" * 24, "パスワード安全だ"],
    ids=["8 characters", "72 bytes", "24 Japanese characters (72 bytes)", "8 Japanese characters"],
)
def test_create_accepts_passwords_at_the_limits(client, admin_headers, mari, password):
    response = client.post(
        "/api/users", json=_new_user_body(mari, password=password), headers=admin_headers
    )
    assert response.status_code == 201
    assert _login(client, "ken@example.com", password).status_code == 200


# ---------------------------------------------------------------------------
# Edit (US5-3, US5-5)


def test_edit_name_and_role(client, admin_headers, ken):
    response = client.patch(
        f"/api/users/{ken.id}",
        json={"full_name": "  Kenji Sato ", "role": ROLE_ADMINISTRATOR},
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Kenji Sato"
    assert response.json()["role"] == "Administrator"

    listed = client.get("/api/users", headers=admin_headers).json()
    assert ("Kenji Sato", "Administrator") in [(u["full_name"], u["role"]) for u in listed]


def test_edit_email_is_normalised(client, admin_headers, ken):
    response = client.patch(
        f"/api/users/{ken.id}", json={"email": " Kenji@Example.com "}, headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["email"] == "kenji@example.com"


def test_edit_to_an_email_used_in_another_letter_case_is_refused(
    client, admin_headers, make_user, ken, db
):
    make_user(email="a@example.com", role=ROLE_CEO)
    response = client.patch(
        f"/api/users/{ken.id}", json={"email": "A@Example.com"}, headers=admin_headers
    )
    assert response.status_code == 409
    assert response.json() == EMAIL_TAKEN
    assert _reload(db, ken).email == "ken@example.com"


def test_edit_keeping_your_own_email_in_another_letter_case_is_allowed(
    client, admin_headers, ken
):
    response = client.patch(
        f"/api/users/{ken.id}", json={"email": "KEN@example.com"}, headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["email"] == "ken@example.com"


def test_edit_database_unique_error_also_gives_email_taken(
    client, admin_headers, make_user, ken, monkeypatch
):
    make_user(email="a@example.com", role=ROLE_CEO)
    monkeypatch.setattr(user_service, "_email_in_use", lambda *args, **kwargs: False)
    response = client.patch(
        f"/api/users/{ken.id}", json={"email": "a@example.com"}, headers=admin_headers
    )
    assert response.status_code == 409
    assert response.json() == EMAIL_TAKEN


@pytest.mark.parametrize(
    ("body", "field", "message"),
    [
        ({"full_name": ""}, "full_name", "Full name must be 1 to 100 characters."),
        ({"full_name": None}, "full_name", "This field cannot be empty."),
        ({"email": "nope"}, "email", "Enter a valid email address."),
        ({"email": None}, "email", "This field cannot be empty."),
        ({"role": "boss"}, "role", "Choose a role."),
        ({"is_active": None}, "is_active", "This field cannot be empty."),
    ],
    ids=["empty name", "null name", "bad email", "null email", "bad role", "null status"],
)
def test_edit_refuses_invalid_fields(client, admin_headers, ken, db, body, field, message):
    response = client.patch(f"/api/users/{ken.id}", json=body, headers=admin_headers)
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {field: message}
    ken = _reload(db, ken)
    assert (ken.full_name, ken.email, ken.role, ken.is_active) == (
        "Ken Sato", "ken@example.com", "Sales Rep", True
    )


def test_deactivate_and_reactivate(client, admin_headers, ken):

    response = client.patch(f"/api/users/{ken.id}", json={"is_active": False}, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["is_active"] is False
    # Inactive: the same message as a wrong password (US5-8).
    assert _login(client, "ken@example.com", PASSWORD).json()["error"]["code"] == "invalid_credentials"

    response = client.patch(f"/api/users/{ken.id}", json={"is_active": True}, headers=admin_headers)
    assert response.json()["is_active"] is True
    assert _login(client, "ken@example.com", PASSWORD).status_code == 200


# ---------------------------------------------------------------------------
# Set a password (US5-7, FR-015)


def test_set_password(client, admin_headers, ken):
    response = client.put(
        f"/api/users/{ken.id}/password", json={"new_password": "brand-new-pass"}, headers=admin_headers
    )
    assert response.status_code == 204
    assert response.content == b""
    assert _login(client, "ken@example.com", PASSWORD).status_code == 401
    assert _login(client, "ken@example.com", "brand-new-pass").status_code == 200


@pytest.mark.parametrize(
    ("password", "message"),
    [("seven77", TOO_SHORT), ("x" * 73, TOO_LONG), ("パ" * 25, TOO_LONG)],
    ids=["7 characters", "73 bytes", "25 Japanese characters"],
)
def test_set_password_refuses_invalid_passwords(
    client, admin_headers, ken, password, message
):
    response = client.put(
        f"/api/users/{ken.id}/password", json={"new_password": password}, headers=admin_headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"new_password": message}
    assert password not in response.text
    assert _login(client, "ken@example.com", PASSWORD).status_code == 200


def test_set_password_does_not_trim(client, admin_headers, ken):
    client.put(
        f"/api/users/{ken.id}/password", json={"new_password": " padded-pass "}, headers=admin_headers
    )
    assert _login(client, "ken@example.com", " padded-pass ").status_code == 200
    assert _login(client, "ken@example.com", "padded-pass").status_code == 401


# ---------------------------------------------------------------------------
# Self-protection (US5-10) and the last active administrator (US5-12)


def _removes_access(how, manager):
    """The two changes that take a user's administrator access away. As a Sales Rep: with a
    correct manager, so the refusal is never about the manager."""
    if how == "deactivate":
        return {"is_active": False}
    return {"role": ROLE_SALES_REP, "manager_id": manager.id}


@pytest.mark.parametrize("how", ["deactivate", "demote"])
def test_administrator_cannot_remove_their_own_access(
    client, admin, admin_headers, make_user, mari, db, how
):
    make_user(role=ROLE_ADMINISTRATOR)  # another active admin, so last_admin would not apply
    response = client.patch(
        f"/api/users/{admin.id}", json=_removes_access(how, mari), headers=admin_headers
    )
    assert response.status_code == 409
    assert response.json() == CANNOT_REMOVE_OWN_ACCESS
    admin = _reload(db, admin)
    assert (admin.is_active, admin.role) == (True, "Administrator")


def test_self_protection_is_checked_before_the_last_admin_count(
    client, admin, admin_headers, mari
):
    # The only active administrator demoting themselves gets the self-protection message.
    response = client.patch(
        f"/api/users/{admin.id}", json=_removes_access("demote", mari), headers=admin_headers
    )
    assert response.json() == CANNOT_REMOVE_OWN_ACCESS


def test_administrator_can_edit_their_own_name(client, admin, admin_headers):
    response = client.patch(
        f"/api/users/{admin.id}",
        json={"full_name": "Aiko T.", "role": ROLE_ADMINISTRATOR, "is_active": True},
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Aiko T."


def test_one_administrator_can_remove_another_while_one_remains(
    client, admin_headers, make_user, mari
):
    ken = make_user(role=ROLE_ADMINISTRATOR)
    yui = make_user(role=ROLE_ADMINISTRATOR)
    response = client.patch(f"/api/users/{ken.id}", json={"is_active": False}, headers=admin_headers)
    assert response.status_code == 200
    response = client.patch(
        f"/api/users/{yui.id}", json=_removes_access("demote", mari), headers=admin_headers
    )
    assert response.status_code == 200


# Through the API the acting administrator is always an active administrator other than the
# target, so one change at a time cannot reach zero. The rule itself is tested on the service
# with an acting user who is not an active administrator (research.md §14).


@pytest.mark.parametrize("how", ["deactivate", "demote"])
def test_last_active_administrator_cannot_be_removed(db, make_user, mari, how):
    last_admin = make_user(role=ROLE_ADMINISTRATOR)
    make_user(role=ROLE_ADMINISTRATOR, is_active=False)  # inactive admins do not count
    acting = make_user(role=ROLE_SALES_REP)
    changes = _removes_access(how, mari)

    with pytest.raises(AppError) as caught:
        user_service.update_user(db, acting, last_admin.id, UserUpdate(**changes))

    assert (caught.value.status, caught.value.code, caught.value.message) == (
        409, *LAST_ADMIN["error"].values()
    )
    last_admin = _reload(db, last_admin)
    assert (last_admin.is_active, last_admin.role, last_admin.token_version) == (
        True, "Administrator", 0
    )


def test_changing_a_sales_rep_never_triggers_the_last_admin_rule(db, make_user):
    make_user(role=ROLE_ADMINISTRATOR)
    acting = make_user(role=ROLE_ADMINISTRATOR)
    sales_rep = make_user(role=ROLE_SALES_REP)
    user_service.update_user(db, acting, sales_rep.id, UserUpdate(is_active=False))
    assert _reload(db, sales_rep).is_active is False


# ---------------------------------------------------------------------------
# No deleting (US5-11, FR-011)


def test_there_is_no_delete_endpoint(client, admin_headers, ken, db):
    response = client.delete(f"/api/users/{ken.id}", headers=admin_headers)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert _reload(db, ken) is not None


def test_the_user_service_has_no_delete_function():
    names = [n.lower() for n in dir(user_service) if callable(getattr(user_service, n))]
    assert not [n for n in names if "delete" in n or "remove" in n]


# ---------------------------------------------------------------------------
# Only administrators (US4-6, US5-5, FR-013)

USER_ENDPOINTS = [
    ("GET", "/api/users", None),
    ("POST", "/api/users", _new_user_body(role=ROLE_SALES_MANAGER)),
    ("GET", "/api/users/{id}", None),
    ("PATCH", "/api/users/{id}", {"full_name": "Changed"}),
    ("PUT", "/api/users/{id}/password", {"new_password": "brand-new-pass"}),
    # 005 phase 1 (T009): endpoint 54.
    ("GET", "/api/users/form-choices", None),
    # 005 phase 6 (T066): endpoint 55.
    ("GET", "/api/users/access-overview", None),
]


@pytest.mark.parametrize(
    ("method", "path", "body"), USER_ENDPOINTS, ids=[f"{m} {p}" for m, p, _ in USER_ENDPOINTS]
)
@pytest.mark.parametrize("role", [ROLE_SALES_REP, ROLE_SALES_MANAGER, ROLE_CEO])
def test_every_other_role_is_refused(
    client, make_user, auth_header, db, role, method, path, body
):
    user = make_user(full_name="Std User", role=role)
    response = client.request(
        method, path.format(id=user.id), json=body, headers=auth_header(user)
    )
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    db.rollback()
    assert db.query(User).count() == 1
    assert _reload(db, user).full_name == "Std User"


def test_demoted_administrator_is_refused_at_their_next_action(
    client, admin_headers, make_user, mari, auth_header
):
    ken = make_user(role=ROLE_ADMINISTRATOR)
    ken_headers = auth_header(ken)
    assert client.get("/api/users", headers=ken_headers).status_code == 200

    client.patch(
        f"/api/users/{ken.id}", json=_removes_access("demote", mari), headers=admin_headers
    )

    response = client.get("/api/users", headers=ken_headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    # Still logged in: a changed role does not end logins.
    assert client.get("/api/me", headers=ken_headers).json()["role"] == "Sales Rep"


# ---------------------------------------------------------------------------
# One lock order: login_attempts, then users, then password_change_attempts (2026-12-23,
# T069; research.md §18 (b) lock order, (f) 3). The statements are recorded as they are sent
# to the database; no real deadlock is needed.

LOCKING_STATEMENTS = (
    "delete from login_attempts",
    "update users",
    "delete from password_change_attempts",
)


@pytest.fixture
def statements(db, test_engine):
    """Every SQL statement sent to the test database from now on, in order (lower case,
    spaces collapsed). Depends on db, so emptying the tables is not recorded. The listener is
    always removed again."""
    recorded = []

    def record(conn, cursor, statement, parameters, context, executemany):
        recorded.append(" ".join(statement.split()).lower())

    event.listen(test_engine, "before_cursor_execute", record)
    try:
        yield recorded
    finally:
        event.remove(test_engine, "before_cursor_execute", record)


def _lock_steps(statements):
    """Only the hashing marker and the statements the lock order is about."""
    steps = []
    for statement in statements:
        if statement == "hash":
            steps.append(statement)
        else:
            steps.extend(kind for kind in LOCKING_STATEMENTS if statement.startswith(kind))
    return steps


def test_setting_a_password_takes_the_locks_in_the_one_order(
    client, admin_headers, ken, statements, monkeypatch, clock
):
    real_hash = user_service.hash_password
    monkeypatch.setattr(
        user_service, "hash_password", lambda password: statements.append("hash") or real_hash(password)
    )

    response = client.put(
        f"/api/users/{ken.id}/password", json={"new_password": "brand-new-pass"}, headers=admin_headers
    )

    assert response.status_code == 204
    # The new hash is made before the first lock.
    assert _lock_steps(statements) == ["hash", *LOCKING_STATEMENTS]


def test_an_email_change_takes_the_locks_in_the_one_order(
    client, admin_headers, ken, statements, clock
):

    response = client.patch(
        f"/api/users/{ken.id}", json={"email": "kenji@example.com"}, headers=admin_headers
    )

    assert response.status_code == 200
    assert _lock_steps(statements) == ["delete from login_attempts", "update users"]
