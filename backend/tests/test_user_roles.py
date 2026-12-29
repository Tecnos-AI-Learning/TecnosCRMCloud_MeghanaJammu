"""Roles and managers of users (specs/005-roles-access User Story 1; FR-001, FR-004 to FR-009,
FR-011, FR-027, FR-029, SC-005; data-model.md "Rules when a user is saved"; contracts/api.md
endpoints 2, 3, 5 to 9 and 54).

Not here: US1-1 (the migration, checked by hand), US1-3 (test_seed.py), US1-13 and US1-14 for one
request each (test_users_admin.py), US1-15 and US1-16 (test_user_concurrency.py), US1-18
(test_own_password.py).

At most 4 active users with Administrator, CEO or Sales Manager and 5 active Sales Reps in one
test, so the seats of phase 8 do not change these tests.
"""

import pytest
from sqlalchemy import event

from app.errors import AppError
from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    ROLES,
    User,
)
from app.schemas.user import UserUpdate
from app.services import user_service

PASSWORD = "correct-password"
OTHER_ROLES = [ROLE_SALES_MANAGER, ROLE_CEO, ROLE_ADMINISTRATOR]
NOT_ADMINISTRATOR = [ROLE_SALES_REP, ROLE_SALES_MANAGER, ROLE_CEO]

CHOOSE_ROLE = "Choose a role."
CHOOSE_MANAGER = "Choose an active Sales Manager as manager."
NO_MANAGER = "Only a Sales Rep has a manager."
FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
EMAIL_TAKEN = {
    "error": {"code": "email_taken", "message": "This email is already used by another user."}
}
OWN_ACCESS = {
    "error": {
        "code": "cannot_remove_own_access",
        "message": "Administrators cannot remove their own access.",
    }
}
HAS_TEAM = {
    "error": {
        "code": "manager_has_team",
        "message": "This Sales Manager still has a team. Give the team another manager first.",
    }
}


def _field_error(field, message):
    return {
        "error": {
            "code": "validation_error",
            "message": "Some fields are not valid.",
            "fields": {field: message},
        }
    }


@pytest.fixture
def aiko(make_user):
    return make_user(full_name="Aiko Tanaka", email="aiko@example.com", role=ROLE_ADMINISTRATOR)


@pytest.fixture
def headers(aiko, auth_header):
    return auth_header(aiko)


@pytest.fixture
def mari(make_user):
    return make_user(full_name="Mari Abe", email="mari@example.com", role=ROLE_SALES_MANAGER)


@pytest.fixture
def ken(make_user, mari):
    return make_user(
        full_name="Ken Mori", email="ken@example.com", role=ROLE_SALES_REP, manager=mari
    )


@pytest.fixture
def nao(make_user):
    """A Sales Rep from before 005: no manager."""
    return make_user(full_name="Nao Ito", email="nao@example.com", role=ROLE_SALES_REP)


@pytest.fixture
def saved(db):
    """saved(user) -> (role, manager_id, is_active) as it is in the database now."""

    def _saved(user):
        db.rollback()
        db.refresh(user)
        return user.role, user.manager_id, user.is_active

    return _saved


@pytest.fixture
def create(client, headers):
    def _create(**fields):
        body = {"full_name": "Yui Sato", "email": "yui@example.com", "password": PASSWORD}
        return client.post("/api/users", json=body | fields, headers=headers)

    return _create


@pytest.fixture
def edit(client, headers):
    def _edit(user, **changes):
        return client.patch(f"/api/users/{user.id}", json=changes, headers=headers)

    return _edit


def _count(db):
    db.rollback()
    return db.query(User).count()


# ---------------------------------------------------------------------------
# The logged-in user and `allowed` (2, 3; FR-004, FR-027)


@pytest.mark.parametrize("role", ROLES)
def test_login_and_me_tell_what_the_user_may_do(client, make_user, role):
    user = make_user(email="someone@example.com", role=role)
    login = client.post(
        "/api/auth/login", json={"email": "someone@example.com", "password": PASSWORD}
    ).json()
    me = client.get("/api/me", headers={"Authorization": f"Bearer {login['access_token']}"}).json()

    assert login["user"] == me
    assert (me["id"], me["role"], me["manager"]) == (user.id, role, None)
    assert me["allowed"] == {
        "manage_users": role == ROLE_ADMINISTRATOR,
        # Phase 2: a CEO creates nothing (FR-003).
        "create": dict.fromkeys(("lead", "account", "contact", "opportunity"), role != ROLE_CEO),
    }


def test_allowed_comes_from_the_permission_check(client, make_user, auth_header, refuse):
    headers = auth_header(make_user(role=ROLE_ADMINISTRATOR))
    refuse("contact", "create")
    allowed = client.get("/api/me", headers=headers).json()["allowed"]
    assert allowed["create"] == {
        "lead": True, "account": True, "contact": False, "opportunity": True
    }


# ---------------------------------------------------------------------------
# US1-2: a Sales Rep from before 005


def test_a_sales_rep_without_a_manager_can_log_in_and_work(client, headers, nao):
    login = client.post("/api/auth/login", json={"email": "nao@example.com", "password": PASSWORD})
    assert login.status_code == 200
    nao_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    account = client.post("/api/accounts", json={"name": "Kobe Steel"}, headers=nao_headers)
    assert account.status_code == 201
    account_id = account.json()["id"]
    edited = client.patch(
        f"/api/accounts/{account_id}", json={"city": "Kobe"}, headers=nao_headers
    )
    assert edited.status_code == 200

    listed = client.get("/api/users", headers=headers).json()
    assert [(u["full_name"], u["manager"]) for u in listed if u["id"] == nao.id] == [
        ("Nao Ito", None)
    ]


def test_without_a_manager_status_and_password_can_still_be_changed(client, headers, edit, nao, saved):
    """FR-009: these are not a save of the details."""
    assert edit(nao, is_active=False).status_code == 200
    assert edit(nao, is_active=True).status_code == 200
    response = client.put(
        f"/api/users/{nao.id}/password", json={"new_password": "brand-new-pass"}, headers=headers
    )
    assert response.status_code == 204
    assert saved(nao) == (ROLE_SALES_REP, None, True)


# ---------------------------------------------------------------------------
# US1-4, US1-20: the choices of the user form (54), the Users page (5, 7)


def test_form_choices_have_the_roles_and_the_active_sales_managers_by_name(
    client, headers, make_user, ken, mari
):
    jun = make_user(full_name="Jun Kato", role=ROLE_SALES_MANAGER)
    make_user(full_name="Bo Inactive", role=ROLE_SALES_MANAGER, is_active=False)
    make_user(full_name="Sato", role=ROLE_CEO)

    response = client.get("/api/users/form-choices", headers=headers)

    assert response.status_code == 200
    assert response.json() == {
        "roles": [
            {"name": "Sales Rep", "needs_manager": True},
            {"name": "Sales Manager", "needs_manager": False},
            {"name": "CEO", "needs_manager": False},
            {"name": "Administrator", "needs_manager": False},
        ],
        "managers": [
            {"id": jun.id, "full_name": "Jun Kato"},
            {"id": mari.id, "full_name": "Mari Abe"},
        ],
    }


def test_form_choices_without_any_active_sales_manager(client, headers, make_user):
    """US1-20: the empty list is what the form's sentence depends on."""
    make_user(role=ROLE_SALES_MANAGER, is_active=False)
    assert client.get("/api/users/form-choices", headers=headers).json()["managers"] == []


def test_create_a_sales_rep_with_a_manager(client, headers, create, mari):
    response = create(role=ROLE_SALES_REP, manager_id=mari.id)

    assert response.status_code == 201, response.text
    expected = (ROLE_SALES_REP, {"id": mari.id, "full_name": "Mari Abe"})
    assert (response.json()["role"], response.json()["manager"]) == expected
    # Also on the Users page (5) and on the user's own page (7).
    listed = client.get("/api/users", headers=headers).json()
    assert [(u["role"], u["manager"]) for u in listed if u["full_name"] == "Yui Sato"] == [expected]
    one = client.get(f"/api/users/{response.json()['id']}", headers=headers).json()
    assert one == response.json()


def test_the_list_loads_all_managers_with_one_query(
    client, headers, make_user, ken, mari, test_engine
):
    jun = make_user(full_name="Jun Kato", role=ROLE_SALES_MANAGER)
    for _ in range(3):
        make_user(role=ROLE_SALES_REP, manager=jun)
    reads = []

    def _record(conn, cursor, statement, parameters, context, executemany):
        if "FROM users" in statement:
            reads.append(statement)

    event.listen(test_engine, "before_cursor_execute", _record)
    try:
        listed = client.get("/api/users", headers=headers).json()
    finally:
        event.remove(test_engine, "before_cursor_execute", _record)

    assert len([u for u in listed if u["manager"]]) == 4
    assert len(reads) == 2, reads  # the login check and the list


# ---------------------------------------------------------------------------
# US1-5, US1-9: the other roles have no manager


@pytest.mark.parametrize("extra", [{}, {"manager_id": None}], ids=["not sent", "null"])
@pytest.mark.parametrize("role", OTHER_ROLES)
def test_create_another_role_without_a_manager(create, role, extra):
    response = create(role=role, **extra)
    assert response.status_code == 201, response.text
    assert (response.json()["role"], response.json()["manager"]) == (role, None)


@pytest.mark.parametrize("role", OTHER_ROLES)
def test_a_manager_for_another_role_is_refused(create, edit, db, make_user, mari, ken, saved, role):
    before = _count(db)
    response = create(role=role, manager_id=mari.id)
    assert (response.status_code, response.json()) == (422, _field_error("manager_id", NO_MANAGER))
    assert _count(db) == before

    # A role and a manager together, for an existing Sales Rep.
    response = edit(ken, role=role, manager_id=mari.id)
    assert (response.status_code, response.json()) == (422, _field_error("manager_id", NO_MANAGER))
    assert saved(ken) == (ROLE_SALES_REP, mari.id, True)

    # Only a manager, for an existing user with that role.
    if role != ROLE_SALES_MANAGER:
        user = make_user(role=role)
        response = edit(user, manager_id=mari.id)
        assert response.json() == _field_error("manager_id", NO_MANAGER)
        assert saved(user) == (role, None, True)


# ---------------------------------------------------------------------------
# US1-6: a Sales Rep needs a correct manager

WRONG_MANAGERS = ["null", "unknown", "inactive", "Sales Rep", "CEO", "Administrator",
                  "text", "true", "float", "list", "zero", "negative", "too large", "very large"]


@pytest.fixture
def wrong_manager(make_user, aiko, nao):
    def _value(which):
        if which == "inactive":
            return make_user(role=ROLE_SALES_MANAGER, is_active=False).id
        if which == "Sales Rep":
            return nao.id
        if which == "CEO":
            return make_user(role=ROLE_CEO).id
        if which == "Administrator":
            return aiko.id
        return {
            "null": None, "unknown": 999_999, "text": "1", "true": True, "float": 1.0,
            "list": [1], "zero": 0, "negative": -1, "too large": 2_147_483_648,
            "very large": 10**200,
        }[which]

    return _value


@pytest.mark.parametrize("which", WRONG_MANAGERS)
def test_a_wrong_manager_is_refused(create, edit, db, ken, mari, saved, wrong_manager, which):
    manager_id = wrong_manager(which)
    expected = (422, _field_error("manager_id", CHOOSE_MANAGER))
    before = _count(db)

    response = create(role=ROLE_SALES_REP, manager_id=manager_id)
    assert (response.status_code, response.json()) == expected
    assert _count(db) == before

    response = edit(ken, manager_id=manager_id)
    assert (response.status_code, response.json()) == expected
    assert saved(ken) == (ROLE_SALES_REP, mari.id, True)


def test_a_new_sales_rep_without_a_manager_is_refused(create, db):
    before = _count(db)
    response = create(role=ROLE_SALES_REP)
    assert (response.status_code, response.json()) == (
        422, _field_error("manager_id", CHOOSE_MANAGER)
    )
    assert _count(db) == before


def test_a_sales_manager_cannot_become_their_own_sales_rep(edit, mari, saved):
    """Edge Cases: until this save Mari IS an active Sales Manager, so this needs its own check."""
    response = edit(mari, role=ROLE_SALES_REP, manager_id=mari.id)
    assert (response.status_code, response.json()) == (
        422, _field_error("manager_id", CHOOSE_MANAGER)
    )
    assert saved(mari) == (ROLE_SALES_MANAGER, None, True)


# ---------------------------------------------------------------------------
# US1-7: the next save of the details of a user from before 005


@pytest.mark.parametrize(
    "changes",
    [
        {"full_name": "Nao I."},
        {"email": "nao.ito@example.com"},
        {"role": ROLE_SALES_REP},
        {"full_name": "Nao I.", "is_active": False},
    ],
    ids=["name", "email", "same role", "name and status"],
)
def test_details_without_a_manager_are_refused(edit, db, nao, changes):
    response = edit(nao, **changes)
    assert (response.status_code, response.json()) == (
        422, _field_error("manager_id", CHOOSE_MANAGER)
    )
    db.rollback()
    db.refresh(nao)
    assert (nao.full_name, nao.email, nao.is_active) == ("Nao Ito", "nao@example.com", True)


def test_details_are_saved_with_a_manager_or_another_role(edit, nao, mari, saved):
    response = edit(nao, full_name="Nao I.", manager_id=mari.id)
    assert response.status_code == 200, response.text
    assert response.json()["manager"] == {"id": mari.id, "full_name": "Mari Abe"}
    assert saved(nao) == (ROLE_SALES_REP, mari.id, True)
    # With a manager, a changed name alone is enough from now on.
    assert edit(nao, full_name="Nao Ito").status_code == 200
    assert saved(nao) == (ROLE_SALES_REP, mari.id, True)


def test_a_sales_rep_without_a_manager_can_get_another_role(edit, nao, saved):
    assert edit(nao, full_name="Nao I.", role=ROLE_CEO).status_code == 200
    assert saved(nao) == (ROLE_CEO, None, True)


# ---------------------------------------------------------------------------
# US1-8: another role removes the manager


@pytest.mark.parametrize("role", OTHER_ROLES)
def test_another_role_removes_the_manager(edit, ken, mari, saved, role):
    response = edit(ken, role=role)
    assert response.status_code == 200, response.text
    assert (response.json()["role"], response.json()["manager"]) == (role, None)
    assert saved(ken) == (role, None, True)

    # A Sales Rep again: a manager must be chosen again.
    response = edit(ken, role=ROLE_SALES_REP)
    assert response.json() == _field_error("manager_id", CHOOSE_MANAGER)
    assert saved(ken) == (role, None, True)
    assert edit(ken, role=ROLE_SALES_REP, manager_id=mari.id).status_code == 200
    assert saved(ken) == (ROLE_SALES_REP, mari.id, True)


# ---------------------------------------------------------------------------
# US1-10: the role itself

WRONG_ROLES = [None, "", "Owner", "sales rep", "Sales Rep ", "admin", "standard", 1, True, ["CEO"], {}]


@pytest.mark.parametrize("role", WRONG_ROLES, ids=repr)
def test_a_wrong_role_is_refused(create, edit, db, ken, mari, saved, role):
    before = _count(db)
    response = create(role=role, manager_id=mari.id)
    assert (response.status_code, response.json()) == (422, _field_error("role", CHOOSE_ROLE))
    assert _count(db) == before

    response = edit(ken, role=role)
    assert (response.status_code, response.json()) == (422, _field_error("role", CHOOSE_ROLE))
    assert saved(ken) == (ROLE_SALES_REP, mari.id, True)


@pytest.mark.parametrize("old", ["admin", "standard"])
def test_the_old_user_type_does_not_count_as_a_role(create, edit, ken, mari, saved, old):
    response = create(user_type=old)
    assert (response.status_code, response.json()) == (422, _field_error("role", CHOOSE_ROLE))
    # In an edit it is an unknown field and ignored.
    assert edit(ken, user_type=old).status_code == 200
    assert saved(ken) == (ROLE_SALES_REP, mari.id, True)


# ---------------------------------------------------------------------------
# US1-11, US1-12: a Sales Manager with a team

STOPS_MANAGING = [{"is_active": False}, {"role": ROLE_CEO}, {"role": ROLE_ADMINISTRATOR},
                  {"role": ROLE_SALES_REP}]
STOPS_IDS = ["deactivate", "CEO", "Administrator", "Sales Rep"]


@pytest.fixture
def jun(make_user):
    return make_user(full_name="Jun Kato", email="jun@example.com", role=ROLE_SALES_MANAGER)


def _with_manager(changes, jun):
    """As a Sales Rep, Mari needs a correct manager, so the refusal is never about that."""
    return changes | {"manager_id": jun.id} if changes.get("role") == ROLE_SALES_REP else changes


@pytest.mark.parametrize("rep_is_active", [True, False], ids=["active rep", "inactive rep"])
@pytest.mark.parametrize("changes", STOPS_MANAGING, ids=STOPS_IDS)
def test_a_sales_manager_with_a_team_stays_one(
    edit, make_user, mari, jun, saved, changes, rep_is_active
):
    make_user(role=ROLE_SALES_REP, manager=mari, is_active=rep_is_active)
    response = edit(mari, **_with_manager(changes, jun))
    assert (response.status_code, response.json()) == (409, HAS_TEAM)
    assert saved(mari) == (ROLE_SALES_MANAGER, None, True)


@pytest.mark.parametrize("changes", STOPS_MANAGING, ids=STOPS_IDS)
def test_when_the_team_has_another_manager_it_is_saved(edit, ken, mari, jun, saved, changes):
    assert edit(ken, manager_id=jun.id).status_code == 200
    changes = _with_manager(changes, jun)
    response = edit(mari, **changes)
    assert response.status_code == 200, response.text
    assert saved(mari) == (
        changes.get("role", ROLE_SALES_MANAGER),
        changes.get("manager_id"),
        changes.get("is_active", True),
    )


def test_other_changes_of_a_sales_manager_with_a_team_are_saved(edit, ken, mari, saved):
    response = edit(
        mari, full_name="Mari A.", email="mari.abe@example.com", role=ROLE_SALES_MANAGER,
        is_active=True,
    )
    assert response.status_code == 200, response.text
    assert response.json()["full_name"] == "Mari A."
    assert saved(ken) == (ROLE_SALES_REP, mari.id, True)


def test_a_deactivated_sales_rep_keeps_the_manager(edit, ken, mari, saved):
    assert edit(ken, is_active=False).status_code == 200
    assert saved(ken) == (ROLE_SALES_REP, mari.id, False)
    assert edit(ken, is_active=True).status_code == 200
    assert saved(ken) == (ROLE_SALES_REP, mari.id, True)


# ---------------------------------------------------------------------------
# Several broken rules: the first one gives the answer (Edge Cases, data-model.md)


def test_a_field_rule_comes_before_an_unknown_user(client, headers):
    response = client.patch("/api/users/999999", json={"role": "boss"}, headers=headers)
    assert (response.status_code, response.json()) == (422, _field_error("role", CHOOSE_ROLE))


def test_an_unknown_user_comes_before_the_manager(client, headers):
    response = client.patch(
        "/api/users/999999", json={"role": ROLE_SALES_REP}, headers=headers
    )
    assert (response.status_code, response.json()) == (404, NOT_FOUND)


def test_a_field_rule_comes_before_the_manager(create):
    response = create(full_name=" ", role=ROLE_SALES_REP)
    assert set(response.json()["error"]["fields"]) == {"full_name"}


def test_the_manager_comes_before_the_own_access(edit, aiko, saved):
    response = edit(aiko, role=ROLE_SALES_REP)
    assert response.json() == _field_error("manager_id", CHOOSE_MANAGER)
    assert saved(aiko) == (ROLE_ADMINISTRATOR, None, True)


def test_the_own_access_comes_before_the_last_administrator_and_the_email(edit, aiko, mari, saved):
    response = edit(
        aiko, role=ROLE_SALES_REP, manager_id=mari.id, email="mari@example.com", is_active=False
    )
    assert (response.status_code, response.json()) == (409, OWN_ACCESS)
    assert saved(aiko) == (ROLE_ADMINISTRATOR, None, True)


def test_the_last_administrator_comes_before_the_email(db, make_user, mari):
    """Only the service can reach this rule with one request (001 research.md §14)."""
    last = make_user(role=ROLE_ADMINISTRATOR)
    acting = make_user(role=ROLE_CEO)
    with pytest.raises(AppError) as caught:
        user_service.update_user(
            db, acting, last.id, UserUpdate(role=ROLE_CEO, email="mari@example.com")
        )
    assert caught.value.code == "last_admin"


def test_the_manager_comes_before_the_team(edit, ken, mari):
    response = edit(mari, role=ROLE_SALES_REP)
    assert response.json() == _field_error("manager_id", CHOOSE_MANAGER)


def test_the_team_comes_before_the_email(edit, ken, mari):
    response = edit(mari, role=ROLE_CEO, email="aiko@example.com")
    assert (response.status_code, response.json()) == (409, HAS_TEAM)


def test_the_manager_comes_before_the_email_of_a_new_user(create):
    response = create(role=ROLE_SALES_REP, email="aiko@example.com")
    assert response.json() == _field_error("manager_id", CHOOSE_MANAGER)


# ---------------------------------------------------------------------------
# Fields sent together: the result counts, all or nothing (Edge Cases)


def test_role_manager_status_and_details_are_saved_together(edit, client, nao, mari, saved):
    response = edit(
        nao, full_name="Nao I.", email="nao.i@example.com", role=ROLE_SALES_REP,
        manager_id=mari.id, is_active=False,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["full_name"], body["email"], body["manager"]["id"], body["is_active"]) == (
        "Nao I.", "nao.i@example.com", mari.id, False
    )
    assert saved(nao) == (ROLE_SALES_REP, mari.id, False)


def test_a_late_refusal_saves_none_of_the_fields(edit, db, ken, mari, jun):
    response = edit(
        ken, full_name="Changed", role=ROLE_CEO, is_active=False, email="mari@example.com"
    )
    assert (response.status_code, response.json()) == (409, EMAIL_TAKEN)
    db.rollback()
    db.refresh(ken)
    assert (ken.full_name, ken.email, ken.role, ken.manager_id, ken.is_active, ken.token_version) == (
        "Ken Mori", "ken@example.com", ROLE_SALES_REP, mari.id, True, 0
    )


def test_an_inactive_sales_manager_becomes_an_active_sales_rep_in_one_request(
    edit, make_user, mari, saved
):
    old = make_user(role=ROLE_SALES_MANAGER, is_active=False)
    response = edit(old, role=ROLE_SALES_REP, manager_id=mari.id, is_active=True)
    assert response.status_code == 200, response.text
    assert saved(old) == (ROLE_SALES_REP, mari.id, True)


# ---------------------------------------------------------------------------
# US1-17: only an Administrator, also about themselves and also with wrong values

USER_REQUESTS = [
    ("GET", "/api/users", None),
    ("GET", "/api/users/form-choices", None),
    ("GET", "/api/users/access-overview", None),
    ("POST", "/api/users",
     {"full_name": "New", "email": "new@example.com", "password": PASSWORD, "role": ROLE_CEO}),
    ("POST", "/api/users", {"role": "boss"}),
    ("GET", "/api/users/{me}", None),
    ("GET", "/api/users/{other}", None),
    ("GET", "/api/users/999999", None),
    ("PATCH", "/api/users/{me}", {"full_name": "Changed"}),
    ("PATCH", "/api/users/{me}", {"role": ROLE_ADMINISTRATOR}),
    ("PATCH", "/api/users/{me}", {"is_active": False}),
    ("PATCH", "/api/users/{other}", {"role": ROLE_CEO}),
    ("PATCH", "/api/users/{other}", {"role": "boss", "email": "wrong"}),
    ("PATCH", "/api/users/999999", {"full_name": "Changed"}),
    ("PUT", "/api/users/{me}/password", {"new_password": "brand-new-pass"}),
    ("PUT", "/api/users/{other}/password", {"new_password": "short"}),
]


@pytest.mark.parametrize("role", NOT_ADMINISTRATOR)
def test_no_user_request_works_for_another_role(client, db, make_user, auth_header, role):
    me = make_user(full_name="Me", role=role)
    other = make_user(full_name="Other", role=ROLE_ADMINISTRATOR)
    headers = auth_header(me)

    def _all_users():
        db.rollback()
        db.expire_all()
        return [
            (u.id, u.full_name, u.email, u.role, u.is_active, u.password_hash, u.token_version)
            for u in db.query(User).order_by(User.id)
        ]

    before = _all_users()
    for method, path, body in USER_REQUESTS:
        response = client.request(
            method, path.format(me=before[0][0], other=before[1][0]), json=body, headers=headers
        )
        assert (response.status_code, response.json()) == (403, FORBIDDEN), (method, path, body)
    assert _all_users() == before


# ---------------------------------------------------------------------------
# US1-19, SC-005: a change counts from the next request, without a new login


def test_a_changed_role_counts_from_the_next_request(client, edit, ken, mari, auth_header, db):
    ken_headers = auth_header(ken)
    assert client.get("/api/users", headers=ken_headers).status_code == 403

    assert edit(ken, role=ROLE_ADMINISTRATOR).status_code == 200
    assert client.get("/api/users", headers=ken_headers).status_code == 200
    me = client.get("/api/me", headers=ken_headers).json()
    assert (me["role"], me["manager"], me["allowed"]["manage_users"]) == (
        ROLE_ADMINISTRATOR, None, True
    )

    assert edit(ken, role=ROLE_SALES_REP, manager_id=mari.id).status_code == 200
    response = client.get("/api/users", headers=ken_headers)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)
    assert client.get("/api/me", headers=ken_headers).json()["allowed"]["manage_users"] is False
    db.rollback()
    db.refresh(ken)
    assert ken.token_version == 0


def test_a_changed_manager_counts_from_the_next_request(client, edit, ken, jun, auth_header):
    ken_headers = auth_header(ken)
    assert client.get("/api/me", headers=ken_headers).json()["manager"]["full_name"] == "Mari Abe"
    assert edit(ken, manager_id=jun.id).status_code == 200
    response = client.get("/api/me", headers=ken_headers)
    assert (response.status_code, response.json()["manager"]) == (
        200, {"id": jun.id, "full_name": "Jun Kato"}
    )
