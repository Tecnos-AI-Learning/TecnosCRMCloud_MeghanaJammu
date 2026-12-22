"""Every Account action and list asks the central permission check (spec US6-3, US6-4, US6-5,
FR-015 to FR-017, SC-004; contracts/api.md "Permission check"; research.md §1).

The module functions permissions.can / require / visible_records are replaced
(monkeypatch) to record the calls, to refuse an action, or to hide records. This works
because the app calls them through the module (`permissions.require(...)`).
Phase 3 adds Contacts (15-18), phase 4 adds delete (14, 19).
"""

import pytest
from sqlalchemy import false, func, select

from app import permissions
from app.models import Account, User

REAL_CAN = permissions.can
REAL_REQUIRE = permissions.require
REAL_VISIBLE_RECORDS = permissions.visible_records

FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}

# The id column of each object type, for hide(type, ids).
ID_COLUMNS = {"account": Account.id, "user": User.id}


# ---------------------------------------------------------------------------
# Helpers


@pytest.fixture
def spy(monkeypatch):
    """Record every call as (function, action, object_type); visible_records has no
    action, so it is recorded as ("visible_records", None, object_type)."""
    calls = []

    def can(user, action, object_type, record=None):
        calls.append(("can", action, object_type))
        return REAL_CAN(user, action, object_type, record)

    def require(user, action, object_type, record=None):
        calls.append(("require", action, object_type))
        return REAL_REQUIRE(user, action, object_type, record)

    def visible_records(user, object_type, query):
        calls.append(("visible_records", None, object_type))
        return REAL_VISIBLE_RECORDS(user, object_type, query)

    monkeypatch.setattr(permissions, "can", can)
    monkeypatch.setattr(permissions, "require", require)
    monkeypatch.setattr(permissions, "visible_records", visible_records)
    return calls


@pytest.fixture
def refuse(monkeypatch):
    """refuse(object_type, action=None): permissions.can says no for that type (and action,
    if given). The real require() asks can(), so it refuses too."""

    def _refuse(object_type, action=None):
        def can(user, act, obj_type, record=None):
            if obj_type == object_type and (action is None or act == action):
                return False
            return REAL_CAN(user, act, obj_type, record)

        monkeypatch.setattr(permissions, "can", can)

    return _refuse


@pytest.fixture
def hide(monkeypatch):
    """hide(object_type, ids=None): visible_records hides every record of that type, or
    only the given ids."""

    def _hide(object_type, ids=None):
        def visible_records(user, obj_type, query):
            query = REAL_VISIBLE_RECORDS(user, obj_type, query)
            if obj_type != object_type:
                return query
            if ids is None:
                return query.where(false())
            return query.where(ID_COLUMNS[object_type].not_in(ids))

        monkeypatch.setattr(permissions, "visible_records", visible_records)

    return _hide


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Tanaka")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _count_accounts(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(Account))


def _assert_calls_include(calls, expected):
    for call in expected:
        assert call in calls, f"missing permission call {call}; recorded: {calls}"


# ---------------------------------------------------------------------------
# (a) Unpatched: an active user may do everything and sees all records (US6-3, FR-017)


def test_active_user_may_do_everything(client, headers, make_account, make_user):
    other = make_user()
    theirs = make_account(owner=other, name="Theirs")

    assert client.post("/api/accounts", json={"name": "Mine"}, headers=headers).status_code == 201
    listed = client.get("/api/accounts", headers=headers).json()
    assert {item["name"] for item in listed} == {"Mine", "Theirs"}
    assert client.get(f"/api/accounts/{theirs.id}", headers=headers).status_code == 200
    response = client.patch(
        f"/api/accounts/{theirs.id}", json={"city": "Kobe"}, headers=headers
    )
    assert response.status_code == 200
    choices = client.get("/api/choices/accounts", headers=headers).json()
    assert {item["name"] for item in choices} == {"Mine", "Theirs"}


# ---------------------------------------------------------------------------
# (b) Every endpoint makes the calls listed in contracts/api.md (SC-004)


def test_10_list_accounts_calls(client, headers, spy):
    assert client.get("/api/accounts", headers=headers).status_code == 200
    _assert_calls_include(
        spy, [("require", "read", "account"), ("visible_records", None, "account")]
    )


def test_11_create_account_calls(client, headers, spy):
    response = client.post("/api/accounts", json={"name": "Kobe"}, headers=headers)
    assert response.status_code == 201
    _assert_calls_include(spy, [("require", "create", "account")])


@pytest.mark.parametrize(("method", "action"), [("GET", "read"), ("PATCH", "edit")])
def test_12_13_one_account_calls_in_order(client, headers, make_account, spy, method, action):
    account = make_account()
    response = client.request(
        method, f"/api/accounts/{account.id}", json={"city": "Kobe"}, headers=headers
    )
    assert response.status_code == 200
    visible = ("visible_records", None, "account")
    required = ("require", action, "account")
    _assert_calls_include(spy, [visible, required])
    assert spy.index(visible) < spy.index(required)  # 404 is decided before 403


def test_13_owner_change_checks_the_user_through_visible_records(
    client, headers, make_account, make_user, spy
):
    account = make_account()
    new_owner = make_user()
    response = client.patch(
        f"/api/accounts/{account.id}", json={"owner_id": new_owner.id}, headers=headers
    )
    assert response.status_code == 200
    _assert_calls_include(
        spy,
        [
            ("visible_records", None, "account"),
            ("require", "edit", "account"),
            ("visible_records", None, "user"),
        ],
    )


def test_20_account_choices_calls(client, headers, spy):
    assert client.get("/api/choices/accounts", headers=headers).status_code == 200
    _assert_calls_include(
        spy, [("require", "read", "account"), ("visible_records", None, "account")]
    )


def test_21_owner_choices_calls(client, headers, spy):
    assert client.get("/api/choices/owners", headers=headers).status_code == 200
    _assert_calls_include(spy, [("visible_records", None, "user")])


def test_22_industry_choices_needs_login_only(client, headers, spy):
    assert client.get("/api/choices/industries", headers=headers).status_code == 200
    assert spy == []  # login only, no permission function (contracts/api.md)


# ---------------------------------------------------------------------------
# (c) Refusing "account": 403 and nothing changed (US6-4)


def test_refused_list(client, headers, refuse):
    refuse("account")
    response = client.get("/api/accounts", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


def test_refused_create(client, db, headers, refuse):
    refuse("account")
    response = client.post("/api/accounts", json={"name": "Kobe"}, headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _count_accounts(db) == 0


def test_refused_read(client, headers, make_account, refuse):
    account = make_account()
    refuse("account")
    response = client.get(f"/api/accounts/{account.id}", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


def test_refused_edit(client, db, headers, make_account, refuse):
    account = make_account(name="Kobe")
    refuse("account")
    response = client.patch(
        f"/api/accounts/{account.id}", json={"name": "Changed"}, headers=headers
    )
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert db.get(Account, account.id).name == "Kobe"


def test_refused_account_choices(client, headers, refuse):
    refuse("account")
    response = client.get("/api/choices/accounts", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


def test_refusing_only_edit_still_allows_reading(client, headers, make_account, refuse):
    account = make_account()
    refuse("account", "edit")
    assert client.get(f"/api/accounts/{account.id}", headers=headers).status_code == 200
    response = client.patch(f"/api/accounts/{account.id}", json={"city": "x"}, headers=headers)
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# (d) Hidden Accounts: not listed, 404 when opened (US6-5, FR-016)


def test_hidden_accounts_are_left_out_of_lists(client, headers, make_account, hide):
    shown = make_account(name="Shown")
    hidden = make_account(name="Hidden")
    hide("account", ids=[hidden.id])

    listed = client.get("/api/accounts", headers=headers).json()
    assert [item["id"] for item in listed] == [shown.id]
    choices = client.get("/api/choices/accounts", headers=headers).json()
    assert [item["id"] for item in choices] == [shown.id]


def test_hiding_every_account_gives_empty_lists(client, headers, make_account, hide):
    make_account()
    hide("account")
    assert client.get("/api/accounts", headers=headers).json() == []
    assert client.get("/api/choices/accounts", headers=headers).json() == []


@pytest.mark.parametrize("method", ["GET", "PATCH"])
def test_hidden_account_is_not_found(client, db, headers, make_account, hide, method):
    account = make_account(name="Hidden")
    hide("account", ids=[account.id])
    response = client.request(
        method, f"/api/accounts/{account.id}", json={"name": "Changed"}, headers=headers
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert db.get(Account, account.id).name == "Hidden"


# ---------------------------------------------------------------------------
# (e) Hidden users: not offered as owner, refused as owner


def test_hidden_user_is_not_an_owner_choice(client, headers, make_user, hide):
    shown = make_user(full_name="Shown User")
    hidden = make_user(full_name="Hidden User")
    hide("user", ids=[hidden.id])

    ids = [item["id"] for item in client.get("/api/choices/owners", headers=headers).json()]
    assert shown.id in ids
    assert hidden.id not in ids


def test_hidden_user_is_refused_as_owner(client, db, me, headers, make_account, make_user, hide):
    hidden = make_user()
    account = make_account(owner=me)
    hide("user", ids=[hidden.id])

    response = client.patch(
        f"/api/accounts/{account.id}", json={"owner_id": hidden.id}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"owner_id": "Choose an active user as owner."}
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert db.get(Account, account.id).owner_id == me.id
