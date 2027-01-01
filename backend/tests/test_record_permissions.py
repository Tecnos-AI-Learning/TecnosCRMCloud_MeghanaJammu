"""Every Account and Contact action and list asks the central permission check (spec US6-3,
US6-4, US6-5, FR-015 to FR-017, SC-004; contracts/api.md "Permission check"; research.md §1).

The fixtures spy, refuse and hide (in conftest.py since 003 T011) replace the module
functions permissions.can / require / visible_records to record the calls, to refuse an
action, or to hide records. This works because the app calls them through the module
(`permissions.require(...)`).
Phase 3 adds Contacts (15-18), phase 4 adds search and delete (14, 19). The last section
checks, one endpoint per case, that none of the built endpoints (BUILT_ENDPOINTS: 10-52;
003 added 23-34 phase by phase, the last ones, 25 and 29, in its phase 4; 004 phase 1 added
45, 004 phase 2 added 35-39, 004 phase 3 added 40 and 41, and 004 phase 4 added 42-44; 009
phase 2 added 46-48, 009 phase 3 added 49 and 50, 009 phase 4 added 51, 009 phase 5 added 52) is left out.
The Opportunity permission checks in detail are in test_opportunity_permissions.py.
"""

from datetime import date

import pytest
from sqlalchemy import func, select

from app.models import Account, Contact

FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}


# ---------------------------------------------------------------------------
# Helpers (spy, refuse and hide come from conftest.py)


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
    assert response.json()["error"]["fields"] == {"owner_id": "Choose an owner from the list."}
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert db.get(Account, account.id).owner_id == me.id


# ===========================================================================
# Contacts, endpoints 15-18 (phase 3, T032)

ACCOUNT_MESSAGE = "Choose an Account from the list."
VISIBLE_ACCOUNT = ("visible_records", None, "account")


def _count_contacts(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(Contact))


def _saved_contact(db, contact_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Contact, contact_id)


def test_active_user_may_do_everything_with_contacts(
    client, headers, make_account, make_contact, make_user
):
    other = make_user()
    account = make_account(owner=other)
    theirs = make_contact(owner=other, account=account, last_name="Theirs")

    response = client.post(
        "/api/contacts", json={"last_name": "Mine", "account_id": account.id}, headers=headers
    )
    assert response.status_code == 201
    listed = client.get("/api/contacts", headers=headers).json()
    assert {item["last_name"] for item in listed} == {"Mine", "Theirs"}
    assert client.get(f"/api/contacts/{theirs.id}", headers=headers).status_code == 200
    response = client.patch(
        f"/api/contacts/{theirs.id}", json={"job_title": "Buyer"}, headers=headers
    )
    assert response.status_code == 200


# (b) Every endpoint makes the calls listed in contracts/api.md (SC-004)


@pytest.mark.parametrize("path", ["/api/contacts", "/api/contacts?account_id=1"])
def test_15_list_contacts_calls(client, headers, spy, path):
    assert client.get(path, headers=headers).status_code == 200
    _assert_calls_include(
        spy, [("require", "read", "contact"), ("visible_records", None, "contact")]
    )


def test_16_create_contact_calls(client, headers, make_account, spy):
    account = make_account()
    response = client.post(
        "/api/contacts", json={"last_name": "Tanaka", "account_id": account.id}, headers=headers
    )
    assert response.status_code == 201
    _assert_calls_include(spy, [("require", "create", "contact"), VISIBLE_ACCOUNT])
    # the permission check comes before the chosen Account is looked at
    assert spy.index(("require", "create", "contact")) < spy.index(VISIBLE_ACCOUNT)


@pytest.mark.parametrize(("method", "action"), [("GET", "read"), ("PATCH", "edit")])
def test_17_18_one_contact_calls_in_order(client, headers, make_contact, spy, method, action):
    contact = make_contact()
    response = client.request(
        method, f"/api/contacts/{contact.id}", json={"job_title": "Buyer"}, headers=headers
    )
    assert response.status_code == 200
    visible = ("visible_records", None, "contact")
    required = ("require", action, "contact")
    _assert_calls_include(spy, [visible, required])
    assert spy.index(visible) < spy.index(required)  # 404 is decided before 403


def test_18_account_change_checks_the_account_through_visible_records(
    client, headers, make_account, make_contact, spy
):
    contact = make_contact()
    account = make_account()
    response = client.patch(
        f"/api/contacts/{contact.id}", json={"account_id": account.id}, headers=headers
    )
    assert response.status_code == 200
    required = ("require", "edit", "contact")
    _assert_calls_include(spy, [required, VISIBLE_ACCOUNT])
    assert spy.index(required) < spy.index(VISIBLE_ACCOUNT)


def test_18_owner_change_checks_the_user_through_visible_records(
    client, headers, make_contact, make_user, spy
):
    contact = make_contact()
    new_owner = make_user()
    response = client.patch(
        f"/api/contacts/{contact.id}", json={"owner_id": new_owner.id}, headers=headers
    )
    assert response.status_code == 200
    _assert_calls_include(
        spy,
        [
            ("visible_records", None, "contact"),
            ("require", "edit", "contact"),
            ("visible_records", None, "user"),
        ],
    )


def test_15_list_checks_accounts_with_one_query(
    client, headers, make_account, make_contact, spy
):
    """5 Contacts linked to 3 different Accounts: the visible Accounts are worked out with
    ONE visible_records(..., "account", ...) call, not one per row (research.md §1)."""
    accounts = [make_account() for _ in range(3)]
    for n in range(5):
        make_contact(account=accounts[n % 3])

    listed = client.get("/api/contacts", headers=headers).json()
    assert len(listed) == 5
    assert all(item["account"] is not None for item in listed)
    assert spy.count(VISIBLE_ACCOUNT) == 1


def test_15_account_filter_checks_the_account_with_one_query(
    client, headers, make_account, make_contact, spy
):
    """?account_id=: the one visible_records(..., "account", ...) call both checks the
    Account and gives its name to every Contact of the result."""
    account = make_account(name="Kobe")
    for _ in range(3):
        make_contact(account=account)

    listed = client.get(f"/api/contacts?account_id={account.id}", headers=headers).json()
    assert len(listed) == 3
    assert all(item["account"] == {"id": account.id, "name": "Kobe"} for item in listed)
    assert spy.count(VISIBLE_ACCOUNT) == 1


# (c) Refusing "contact": 403 and nothing changed (US6-4)


def test_refused_contact_list(client, headers, make_account, refuse):
    account = make_account()
    refuse("contact")
    for path in ["/api/contacts", f"/api/contacts?account_id={account.id}"]:
        response = client.get(path, headers=headers)
        assert response.status_code == 403
        assert response.json() == FORBIDDEN


def test_refused_contact_create(client, db, headers, refuse):
    refuse("contact")
    response = client.post("/api/contacts", json={"last_name": "Tanaka"}, headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _count_contacts(db) == 0


def test_refused_contact_read(client, headers, make_contact, refuse):
    contact = make_contact()
    refuse("contact")
    response = client.get(f"/api/contacts/{contact.id}", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


def test_refused_contact_edit(client, db, headers, make_contact, refuse):
    contact = make_contact(last_name="Tanaka")
    refuse("contact")
    response = client.patch(
        f"/api/contacts/{contact.id}", json={"last_name": "Changed"}, headers=headers
    )
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _saved_contact(db, contact.id).last_name == "Tanaka"


def test_refused_contact_edit_comes_before_the_account_check(
    client, db, headers, make_contact, refuse
):
    """Order of checks: require (403) before the chosen account_id (422)."""
    contact = make_contact()
    refuse("contact", "edit")
    response = client.patch(
        f"/api/contacts/{contact.id}", json={"account_id": 999999}, headers=headers
    )
    assert response.status_code == 403


# (d) Hidden Contacts: not listed, 404 when opened (US6-5, FR-016)


def test_hidden_contacts_are_left_out_of_lists(client, headers, make_account, make_contact, hide):
    account = make_account()
    shown = make_contact(account=account)
    hidden = make_contact(account=account)
    hide("contact", ids=[hidden.id])

    assert [item["id"] for item in client.get("/api/contacts", headers=headers).json()] == [
        shown.id
    ]
    section = client.get(f"/api/contacts?account_id={account.id}", headers=headers).json()
    assert [item["id"] for item in section] == [shown.id]


def test_hiding_every_contact_gives_empty_lists(client, headers, make_account, make_contact, hide):
    account = make_account()
    make_contact(account=account)
    hide("contact")
    assert client.get("/api/contacts", headers=headers).json() == []
    assert client.get(f"/api/contacts?account_id={account.id}", headers=headers).json() == []


@pytest.mark.parametrize("method", ["GET", "PATCH"])
def test_hidden_contact_is_not_found(client, db, headers, make_contact, hide, method):
    contact = make_contact(last_name="Hidden")
    hide("contact", ids=[contact.id])
    response = client.request(
        method, f"/api/contacts/{contact.id}", json={"last_name": "Changed"}, headers=headers
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert _saved_contact(db, contact.id).last_name == "Hidden"


# Hidden Accounts: shown as account null, refused as a choice, hidden link kept (research.md §1)


def test_hidden_account_is_null_in_list_and_page(
    client, headers, make_account, make_contact, hide
):
    shown = make_account(name="Shown")
    hidden = make_account(name="Hidden")
    with_shown = make_contact(account=shown, last_name="A")
    with_hidden = make_contact(account=hidden, last_name="B")
    hide("account", ids=[hidden.id])

    listed = {item["id"]: item for item in client.get("/api/contacts", headers=headers).json()}
    assert listed[with_shown.id]["account"] == {"id": shown.id, "name": "Shown"}
    assert listed[with_hidden.id]["account"] is None

    body = client.get(f"/api/contacts/{with_hidden.id}", headers=headers).json()
    assert body["account"] is None


def test_account_filter_of_a_hidden_account_gives_empty_list(
    client, headers, make_account, make_contact, hide
):
    """A hidden Account looks like an unknown one: its Contacts section is [] even for
    Contacts the user may see (FR-016)."""
    shown = make_account()
    hidden = make_account()
    in_shown = make_contact(account=shown)
    make_contact(account=hidden)
    hide("account", ids=[hidden.id])

    assert client.get(f"/api/contacts?account_id={hidden.id}", headers=headers).json() == []
    assert client.get("/api/contacts?account_id=999999", headers=headers).json() == []
    section = client.get(f"/api/contacts?account_id={shown.id}", headers=headers).json()
    assert [item["id"] for item in section] == [in_shown.id]


def test_hidden_account_cannot_be_chosen(client, db, headers, make_account, make_contact, hide):
    hidden = make_account()
    contact = make_contact()
    hide("account", ids=[hidden.id])

    response = client.post(
        "/api/contacts", json={"last_name": "Tanaka", "account_id": hidden.id}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"account_id": ACCOUNT_MESSAGE}
    assert _count_contacts(db) == 1  # only the existing one

    response = client.patch(
        f"/api/contacts/{contact.id}", json={"account_id": hidden.id}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"account_id": ACCOUNT_MESSAGE}
    assert _saved_contact(db, contact.id).account_id is None


def test_patch_of_other_fields_keeps_a_hidden_account_link(
    client, db, headers, make_account, make_contact, hide
):
    hidden = make_account()
    contact = make_contact(account=hidden)
    hide("account", ids=[hidden.id])

    response = client.patch(
        f"/api/contacts/{contact.id}", json={"job_title": "Buyer"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["account"] is None  # not shown ...
    saved = _saved_contact(db, contact.id)
    assert saved.account_id == hidden.id  # ... but still linked
    assert saved.job_title == "Buyer"


# ===========================================================================
# Search and delete, endpoints 10 / 15 with ?q= and 14 / 19 (phase 4, T046)

@pytest.mark.parametrize(
    ("path", "object_type"),
    [("/api/accounts?q=kobe", "account"), ("/api/contacts?q=tana", "contact")],
)
def test_search_makes_the_list_calls(client, headers, spy, path, object_type):
    assert client.get(path, headers=headers).status_code == 200
    _assert_calls_include(
        spy, [("require", "read", object_type), ("visible_records", None, object_type)]
    )


def _make(object_type, make_account, make_contact):
    return make_account() if object_type == "account" else make_contact()


def _exists(db, object_type, record_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    model = Account if object_type == "account" else Contact
    return db.get(model, record_id) is not None


@pytest.mark.parametrize("object_type", ["account", "contact"])
def test_14_19_delete_calls_in_order(
    client, headers, make_account, make_contact, spy, object_type
):
    record = _make(object_type, make_account, make_contact)
    response = client.delete(f"/api/{object_type}s/{record.id}", headers=headers)
    assert response.status_code == 204
    visible = ("visible_records", None, object_type)
    required = ("require", "delete", object_type)
    _assert_calls_include(spy, [visible, required])
    assert spy.index(visible) < spy.index(required)  # 404 is decided before 403


@pytest.mark.parametrize("object_type", ["account", "contact"])
def test_refused_delete_keeps_the_record(
    client, db, headers, make_account, make_contact, refuse, object_type
):
    """US6-4: refusing delete -> 403 and the record still exists; reading still works."""
    record = _make(object_type, make_account, make_contact)
    refuse(object_type, "delete")
    response = client.delete(f"/api/{object_type}s/{record.id}", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _exists(db, object_type, record.id)
    assert client.get(f"/api/{object_type}s/{record.id}", headers=headers).status_code == 200


@pytest.mark.parametrize("object_type", ["account", "contact"])
def test_hidden_record_cannot_be_deleted(
    client, db, headers, make_account, make_contact, hide, object_type
):
    """US6-5: a record the user may not see -> 404, and it still exists."""
    record = _make(object_type, make_account, make_contact)
    hide(object_type, ids=[record.id])
    response = client.delete(f"/api/{object_type}s/{record.id}", headers=headers)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert _exists(db, object_type, record.id)


def test_account_delete_clears_hidden_contacts_too(
    client, db, headers, make_account, make_contact, hide
):
    """The database clears account_id on every Contact of the deleted Account, also on a
    Contact the user may not see (research.md §5, spec Edge Cases)."""
    account = make_account()
    hidden = make_contact(account=account)
    hide("contact", ids=[hidden.id])
    assert client.delete(f"/api/accounts/{account.id}", headers=headers).status_code == 204
    assert _saved_contact(db, hidden.id).account_id is None


# ===========================================================================
# Every built endpoint (10-52) asks the central permission check (SC-004, T046;
# 003 SC-006, T013, T024, T045, T059; 004 T009, T018, T033, T049; 009 T012, T025, T031, T038)
#
# One case per endpoint; each case makes its own records and its own request, so it passes
# when run alone. The detailed spy tests above check WHICH calls each endpoint makes; this
# one makes sure none of the endpoints in BUILT_ENDPOINTS is left out.

# number -> function(make_account, make_contact, make_opportunity, make_lead, make_activity)
# giving (method, path, json body, status). make_lead (004 T009) is used by the Lead endpoints
# 35-44: phase 2 added 35-39, phase 3 added 40 and 41, phase 4 added 42-44. make_activity (009
# T012) is used by the Activity endpoints from 48 on.
ENDPOINT_REQUESTS = {
    10: lambda a, c, o, ld, ac: ("GET", "/api/accounts", None, 200),
    11: lambda a, c, o, ld, ac: ("POST", "/api/accounts", {"name": "Kobe"}, 201),
    12: lambda a, c, o, ld, ac: ("GET", f"/api/accounts/{a().id}", None, 200),
    13: lambda a, c, o, ld, ac: ("PATCH", f"/api/accounts/{a().id}", {"city": "Kobe"}, 200),
    14: lambda a, c, o, ld, ac: ("DELETE", f"/api/accounts/{a().id}", None, 204),
    15: lambda a, c, o, ld, ac: ("GET", "/api/contacts", None, 200),
    16: lambda a, c, o, ld, ac: ("POST", "/api/contacts", {"last_name": "Tanaka"}, 201),
    17: lambda a, c, o, ld, ac: ("GET", f"/api/contacts/{c().id}", None, 200),
    18: lambda a, c, o, ld, ac: ("PATCH", f"/api/contacts/{c().id}", {"job_title": "Buyer"}, 200),
    19: lambda a, c, o, ld, ac: ("DELETE", f"/api/contacts/{c().id}", None, 204),
    20: lambda a, c, o, ld, ac: ("GET", "/api/choices/accounts", None, 200),
    21: lambda a, c, o, ld, ac: ("GET", "/api/choices/owners", None, 200),
    22: lambda a, c, o, ld, ac: ("GET", "/api/choices/industries", None, 200),
    # 003 phase 2 (T024): Opportunities list, create, read, edit, delete.
    23: lambda a, c, o, ld, ac: ("GET", "/api/opportunities", None, 200),
    24: lambda a, c, o, ld, ac: (
        "POST",
        "/api/opportunities",
        {"name": "Kobe renewal", "account_id": a().id, "expected_close_date": "2027-01-20"},
        201,
    ),
    26: lambda a, c, o, ld, ac: ("GET", f"/api/opportunities/{o().id}", None, 200),
    27: lambda a, c, o, ld, ac: (
        "PATCH",
        f"/api/opportunities/{o().id}",
        {"opened_stage": "New", "description": "Changed"},
        200,
    ),
    28: lambda a, c, o, ld, ac: ("DELETE", f"/api/opportunities/{o().id}", None, 204),
    # 003 phase 4 (T059): the board and move.
    25: lambda a, c, o, ld, ac: ("GET", "/api/opportunities/board", None, 200),
    29: lambda a, c, o, ld, ac: (
        "POST",
        f"/api/opportunities/{o().id}/move",
        {"stage": "Discovery"},
        200,
    ),
    # 003 phase 3 (T045): Won, Lost, reopen.
    30: lambda a, c, o, ld, ac: ("POST", f"/api/opportunities/{o(amount=1000).id}/won", None, 200),
    31: lambda a, c, o, ld, ac: (
        "POST",
        f"/api/opportunities/{o().id}/lost",
        {"lost_reason": "Price"},
        200,
    ),
    32: lambda a, c, o, ld, ac: (
        "POST",
        f"/api/opportunities/{o(stage='Won', amount=1000, closed_date=date(2026, 12, 1)).id}"
        "/reopen",
        {"stage": "New"},
        200,
    ),
    # 003 phase 1 (T013): the stage and lost reason lists.
    33: lambda a, c, o, ld, ac: ("GET", "/api/choices/stages", None, 200),
    34: lambda a, c, o, ld, ac: ("GET", "/api/choices/lost-reasons", None, 200),
    # 004 phase 1 (T009): the Lead lists.
    45: lambda a, c, o, ld, ac: ("GET", "/api/choices/lead-lists", None, 200),
    # 004 phase 2 (T018): Leads list, create, read, edit, delete.
    35: lambda a, c, o, ld, ac: ("GET", "/api/leads", None, 200),
    36: lambda a, c, o, ld, ac: (
        "POST",
        "/api/leads",
        {"last_name": "Tanaka", "company": "Kobe Steel Works", "email": "aiko@example.com"},
        201,
    ),
    37: lambda a, c, o, ld, ac: ("GET", f"/api/leads/{ld().id}", None, 200),
    38: lambda a, c, o, ld, ac: (
        "PATCH",
        f"/api/leads/{ld().id}",
        {"opened_stage": "New", "job_title": "Buyer"},
        200,
    ),
    39: lambda a, c, o, ld, ac: ("DELETE", f"/api/leads/{ld().id}", None, 204),
    # 004 phase 3 (T033): Not a fit and Reopen.
    40: lambda a, c, o, ld, ac: (
        "POST",
        f"/api/leads/{ld().id}/not-a-fit",
        {"not_a_fit_reason": "No need"},
        200,
    ),
    41: lambda a, c, o, ld, ac: (
        "POST",
        f"/api/leads/{ld(stage='Not a fit', not_a_fit_reason='No need').id}/reopen",
        {"stage": "New"},
        200,
    ),
    # 004 phase 4 (T049): Convert.
    42: lambda a, c, o, ld, ac: ("GET", f"/api/leads/{ld().id}/convert", None, 200),
    43: lambda a, c, o, ld, ac: (
        "GET",
        f"/api/leads/{ld().id}/convert/contacts?account_id={a().id}",
        None,
        200,
    ),
    44: lambda a, c, o, ld, ac: (
        "POST",
        f"/api/leads/{ld().id}/convert",
        {"account_choice": "new", "contact_choice": "new", "opportunity": None},
        200,
    ),
    # 009 phase 2 (T012): the Activities of a record, log, delete.
    46: lambda a, c, o, ld, ac: ("GET", f"/api/activities?account_id={a().id}", None, 200),
    47: lambda a, c, o, ld, ac: (
        "POST",
        "/api/activities",
        {"opportunity_id": o().id, "type": "Call", "activity_date": "2026-12-01", "text": "Hi"},
        201,
    ),
    48: lambda a, c, o, ld, ac: ("DELETE", f"/api/activities/{ac().id}", None, 204),
    # 009 phase 3 (T025): Done and Not done.
    49: lambda a, c, o, ld, ac: (
        "POST",
        f"/api/activities/{ac(next_action='Send', due_date=date(2026, 12, 28)).id}/done",
        None,
        200,
    ),
    50: lambda a, c, o, ld, ac: (
        "POST",
        f"/api/activities/{ac(next_action='Send', due_date=date(2026, 12, 28), is_done=True).id}"
        "/not-done",
        None,
        200,
    ),
    # 009 phase 4 (T031): My Day.
    51: lambda a, c, o, ld, ac: ("GET", "/api/my-day", None, 200),
    # 009 phase 5 (T038): the quiet panel.
    52: lambda a, c, o, ld, ac: ("GET", "/api/my-day/quiet-deals", None, 200),
}

# contracts/api.md: endpoints 22, 33, 34 and 45 need a login only, no permission function.
LOGIN_ONLY_ENDPOINTS = {22, 33, 34, 45}

# The endpoints that exist now: 10-34 (002 and 003), 45 (004 phase 1), 35-39 (004 phase 2),
# 40-41 (004 phase 3), 42-44 (004 phase 4), 46-48 (009 phase 2), 49-50 (009 phase 3), 51 (009 phase 4)
# and 52 (009 phase 5), so 10-52. The test below checks that ENDPOINT_REQUESTS has a case for each of them, and for
# no other.
BUILT_ENDPOINTS = range(10, 53)


def test_endpoint_list_covers_every_built_endpoint():
    assert sorted(ENDPOINT_REQUESTS) == sorted(BUILT_ENDPOINTS)


@pytest.mark.parametrize("number", sorted(ENDPOINT_REQUESTS), ids=str)
def test_every_endpoint_asks_the_permission_check(
    client, headers, make_account, make_contact, make_opportunity, make_lead, make_activity,
    spy, number, clock
):
    method, path, body, status = ENDPOINT_REQUESTS[number](
        make_account, make_contact, make_opportunity, make_lead, make_activity
    )
    spy.clear()  # count only the calls made by the request itself
    response = client.request(method, path, json=body, headers=headers)
    assert response.status_code == status, response.text
    if number in LOGIN_ONLY_ENDPOINTS:
        assert spy == []
    else:
        assert spy, f"endpoint {number} ({method} {path}) made no permission call"
