"""Every Lead endpoint asks the central permission check (specs/004-leads US6-2..US6-6,
FR-029..FR-031, FR-033, SC-007; contracts/api.md endpoints 35-39, "Order of checks").

Phase 2 (T023): endpoints 35-39 with spy, refuse and hide, and the owner change (US6-2).
Phase 3 (T036) added 40 and 41 (both count as "edit", FR-010); phase 4 (T052) added Convert,
42-44 (US2-16, US2-18, US6-5, US6-7, FR-023, FR-028). The fixtures spy, refuse and hide
(conftest.py) replace
permissions.can / require / visible_records to record the calls, refuse an action or hide
records. This works because the app calls them through the module (`permissions.require`).
Every time comes from the `clock` fixture.
"""

import pytest
from sqlalchemy import func, select

from app import permissions
from app.models import Account, Contact, Lead, Opportunity

FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
OWNER_MESSAGE = "Choose an owner from the list."

VISIBLE_LEAD = ("visible_records", None, "lead")
VISIBLE_USER = ("visible_records", None, "user")


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Sato")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _assert_calls_include(calls, expected):
    for call in expected:
        assert call in calls, f"missing permission call {call}; recorded: {calls}"


def _count(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(Lead))


def _saved(db, lead_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Lead, lead_id)


NEW_BODY = {"last_name": "Tanaka", "company": "Kobe Steel Works", "email": "aiko@example.com"}


# ---------------------------------------------------------------------------
# The calls of contracts/api.md (US6-3, FR-030, SC-007)


@pytest.mark.parametrize(
    "query", ["", "?group=open", "?group=not_a_fit", "?group=converted", "?group=all&q=kobe"]
)
def test_35_list_calls_require_then_visible_records(client, headers, make_lead, spy, query):
    make_lead(company="Kobe")
    spy.clear()
    assert client.get(f"/api/leads{query}", headers=headers).status_code == 200
    required = ("require", "read", "lead")
    _assert_calls_include(spy, [required, VISIBLE_LEAD])
    assert spy.index(required) < spy.index(VISIBLE_LEAD)


def test_36_create_calls(client, headers, spy):
    response = client.post("/api/leads", json=NEW_BODY, headers=headers)
    assert response.status_code == 201
    _assert_calls_include(spy, [("require", "create", "lead")])


@pytest.mark.parametrize(
    ("method", "action", "body", "status"),
    [
        ("GET", "read", None, 200),
        ("PATCH", "edit", {"opened_stage": "New", "job_title": "Buyer"}, 200),
        ("DELETE", "delete", None, 204),
    ],
)
def test_37_38_39_one_lead_calls_in_order(
    client, headers, make_lead, spy, method, action, body, status
):
    lead = make_lead()
    spy.clear()
    response = client.request(method, f"/api/leads/{lead.id}", json=body, headers=headers)
    assert response.status_code == status
    required = ("require", action, "lead")
    _assert_calls_include(spy, [VISIBLE_LEAD, required])
    assert spy.index(VISIBLE_LEAD) < spy.index(required)  # 404 is decided before 403


def test_38_owner_change_checks_the_user_through_visible_records(
    client, headers, make_lead, make_user, spy
):
    lead = make_lead()
    new_owner = make_user()
    spy.clear()
    response = client.patch(
        f"/api/leads/{lead.id}",
        json={"opened_stage": "New", "owner_id": new_owner.id},
        headers=headers,
    )
    assert response.status_code == 200
    required = ("require", "edit", "lead")
    _assert_calls_include(spy, [VISIBLE_LEAD, required, VISIBLE_USER])
    assert spy.index(required) < spy.index(VISIBLE_USER)


# ---------------------------------------------------------------------------
# Refused: 403 and nothing changed (US6-4)


@pytest.mark.parametrize("query", ["", "?group=all", "?q=kobe"])
def test_refused_list(client, headers, refuse, query):
    refuse("lead")
    response = client.get(f"/api/leads{query}", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


def test_refused_create(client, db, headers, refuse):
    refuse("lead", "create")
    response = client.post("/api/leads", json=NEW_BODY, headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _count(db) == 0


def test_refused_create_comes_before_email_or_phone(client, headers, refuse):
    """contracts "Order of checks": 403 (step 4) before email or phone (step 6)."""
    refuse("lead", "create")
    body = {"last_name": "Tanaka", "company": "Kobe"}
    response = client.post("/api/leads", json=body, headers=headers)
    assert response.json() == FORBIDDEN


def test_refused_read(client, headers, make_lead, refuse):
    lead = make_lead()
    refuse("lead", "read")
    response = client.get(f"/api/leads/{lead.id}", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


def test_refused_edit(client, db, headers, make_lead, refuse):
    lead = make_lead(last_name="Kept")
    refuse("lead", "edit")
    response = client.patch(
        f"/api/leads/{lead.id}", json={"opened_stage": "New", "last_name": "X"}, headers=headers
    )
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _saved(db, lead.id).last_name == "Kept"
    # Reading still works.
    assert client.get(f"/api/leads/{lead.id}", headers=headers).status_code == 200


@pytest.mark.parametrize(
    ("stage", "body"),
    [
        ("Converted", {"opened_stage": "New", "job_title": "x"}),  # before the 409
        ("New", {"opened_stage": "New", "email": None, "phone": None}),  # before the 422
        ("New", {"opened_stage": "New", "owner_id": 999999}),  # before the owner check
    ],
)
def test_refused_edit_comes_before_the_state_and_the_service_rules(
    client, headers, make_lead, refuse, spy, stage, body
):
    lead = make_lead(stage=stage)
    refuse("lead", "edit")
    response = client.patch(f"/api/leads/{lead.id}", json=body, headers=headers)
    assert response.json() == FORBIDDEN
    assert VISIBLE_USER not in spy


@pytest.mark.parametrize("stage", ["New", "Converted"])
def test_refused_delete_keeps_the_lead(client, db, headers, make_lead, refuse, stage):
    """403 before the 409 of a converted Lead."""
    lead = make_lead(stage=stage)
    refuse("lead", "delete")
    response = client.delete(f"/api/leads/{lead.id}", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _saved(db, lead.id) is not None


# ---------------------------------------------------------------------------
# Hidden Leads: never listed, 404 when opened (US6-6, FR-030)


def test_hidden_leads_are_left_out_of_every_group_and_search(client, headers, make_lead, hide):
    shown = make_lead(company="Kobe Steel")
    hidden = make_lead(company="Kobe Port")
    hidden_naf = make_lead(company="Kobe Bank", stage="Not a fit", not_a_fit_reason="No need")
    hidden_conv = make_lead(company="Kobe Air", stage="Converted")
    hide("lead", ids=[hidden.id, hidden_naf.id, hidden_conv.id])

    def ids(query):
        return [item["id"] for item in client.get(f"/api/leads{query}", headers=headers).json()]

    assert ids("") == [shown.id]
    assert ids("?q=kobe") == [shown.id]
    assert ids("?group=not_a_fit") == []
    assert ids("?group=converted") == []
    assert ids("?group=all&q=kobe") == [shown.id]


def test_hiding_every_lead_gives_empty_lists(client, headers, make_lead, hide):
    make_lead()
    hide("lead")
    for group in ("open", "not_a_fit", "converted", "all"):
        assert client.get(f"/api/leads?group={group}", headers=headers).json() == []


@pytest.mark.parametrize(
    ("method", "body"),
    [
        ("GET", None),
        ("PATCH", {"opened_stage": "New", "last_name": "Changed"}),
        ("DELETE", None),
    ],
)
def test_hidden_lead_is_not_found(client, db, headers, make_lead, hide, method, body):
    lead = make_lead(last_name="Hidden")
    hide("lead", ids=[lead.id])
    response = client.request(method, f"/api/leads/{lead.id}", json=body, headers=headers)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    saved = _saved(db, lead.id)
    assert saved is not None and saved.last_name == "Hidden"


def test_hidden_lead_is_not_found_before_the_permission_check(
    client, headers, make_lead, hide, refuse
):
    """404 before 403: a hidden Lead does not reveal whether the action would be refused."""
    lead = make_lead()
    hide("lead", ids=[lead.id])
    refuse("lead")
    response = client.get(f"/api/leads/{lead.id}", headers=headers)
    assert response.json() == NOT_FOUND


# ---------------------------------------------------------------------------
# Owner (US6-1, US6-2, FR-029)


def test_owner_change_to_an_active_user(client, db, headers, make_lead, make_user):
    lead = make_lead()
    ken = make_user(full_name="Ken Mori")
    response = client.patch(
        f"/api/leads/{lead.id}", json={"opened_stage": "New", "owner_id": ken.id}, headers=headers
    )
    assert response.status_code == 200, response.text
    assert response.json()["owner"] == {"id": ken.id, "full_name": "Ken Mori", "is_active": True}
    assert _saved(db, lead.id).owner_id == ken.id


@pytest.mark.parametrize("who", ["inactive", "unknown", "hidden"])
def test_owner_change_to_an_inactive_unknown_or_hidden_user_is_refused(
    client, db, headers, make_lead, make_user, hide, who
):
    original = make_user()
    lead = make_lead(owner=original)
    if who == "inactive":
        owner_id = make_user(is_active=False).id
    elif who == "unknown":
        owner_id = 999999
    else:
        owner_id = make_user().id
        hide("user", ids=[owner_id])
    response = client.patch(
        f"/api/leads/{lead.id}", json={"opened_stage": "New", "owner_id": owner_id}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"owner_id": OWNER_MESSAGE}
    assert _saved(db, lead.id).owner_id == original.id


def test_owner_null_is_refused(client, headers, make_lead):
    lead = make_lead()
    response = client.patch(
        f"/api/leads/{lead.id}", json={"opened_stage": "New", "owner_id": None}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"owner_id": "This field cannot be empty."}


def test_editing_other_fields_keeps_an_inactive_owner(client, db, headers, make_lead, make_user):
    inactive = make_user(full_name="Old Owner", is_active=False)
    lead = make_lead(owner=inactive)
    response = client.patch(
        f"/api/leads/{lead.id}", json={"opened_stage": "New", "job_title": "Buyer"}, headers=headers
    )
    assert response.status_code == 200, response.text
    assert response.json()["owner"] == {
        "id": inactive.id, "full_name": "Old Owner", "is_active": False
    }
    assert _saved(db, lead.id).owner_id == inactive.id


# ===========================================================================
# Phase 3 (T036): Mark as Not a fit (40) and Reopen (41), action "edit" (FR-010)

# (stage of the Lead, path, body) of a request that succeeds.
ACTIONS = {
    40: ("New", "not-a-fit", {"not_a_fit_reason": "No need"}),
    41: ("Not a fit", "reopen", {"stage": "Contacted"}),
}


def _lead_for(make_lead, number, **fields):
    stage = ACTIONS[number][0]
    if stage == "Not a fit":
        fields.setdefault("not_a_fit_reason", "No reply")
    return make_lead(stage=stage, **fields)


def _act(client, headers, number, lead_id, body=None):
    _, path, default_body = ACTIONS[number]
    return client.post(
        f"/api/leads/{lead_id}/{path}",
        json=default_body if body is None else body,
        headers=headers,
    )


@pytest.mark.parametrize("number", [40, 41])
def test_40_41_call_visible_records_then_require_edit(client, headers, make_lead, spy, number):
    lead = _lead_for(make_lead, number)
    spy.clear()
    response = _act(client, headers, number, lead.id)
    assert response.status_code == 200, response.text
    required = ("require", "edit", "lead")
    _assert_calls_include(spy, [VISIBLE_LEAD, required])
    assert spy.index(VISIBLE_LEAD) < spy.index(required)  # 404 is decided before 403


@pytest.mark.parametrize("number", [40, 41])
def test_40_41_refused_edit_changes_nothing(client, db, headers, make_lead, refuse, number):
    lead = _lead_for(make_lead, number)
    stage = lead.stage
    refuse("lead", "edit")
    response = _act(client, headers, number, lead.id)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    saved = _saved(db, lead.id)
    assert (saved.stage, saved.not_a_fit_reason) == (
        stage,
        "No reply" if stage == "Not a fit" else None,
    )
    # Reading still works.
    assert client.get(f"/api/leads/{lead.id}", headers=headers).status_code == 200


@pytest.mark.parametrize(
    ("number", "stage", "body"),
    [
        (40, "Not a fit", {"not_a_fit_reason": "No need"}),  # before lead_already_not_a_fit
        (40, "Converted", {"not_a_fit_reason": "No need"}),  # before lead_converted
        (40, "New", {}),  # before "Choose a reason."
        (40, "New", {"not_a_fit_reason": "Other"}),  # before the note rule
        (41, "New", {"stage": "Qualified"}),  # before lead_already_open
        (41, "Converted", {"stage": "New"}),  # before lead_converted
    ],
)
def test_40_41_refused_edit_comes_before_the_state_and_the_reason(
    client, headers, make_lead, refuse, number, stage, body
):
    extra = {"not_a_fit_reason": "No reply"} if stage == "Not a fit" else {}
    lead = make_lead(stage=stage, **extra)
    refuse("lead", "edit")
    response = _act(client, headers, number, lead.id, body)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


@pytest.mark.parametrize("number", [40, 41])
def test_40_41_hidden_lead_is_not_found(client, db, headers, make_lead, hide, number):
    lead = _lead_for(make_lead, number)
    stage = lead.stage
    hide("lead", ids=[lead.id])
    response = _act(client, headers, number, lead.id)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert _saved(db, lead.id).stage == stage


@pytest.mark.parametrize("number", [40, 41])
def test_40_41_hidden_lead_is_not_found_before_the_permission_check(
    client, headers, make_lead, hide, refuse, number
):
    lead = _lead_for(make_lead, number)
    hide("lead", ids=[lead.id])
    refuse("lead", "edit")
    response = _act(client, headers, number, lead.id)
    assert response.json() == NOT_FOUND


def test_40_hidden_lead_without_a_reason_is_not_found(client, headers, make_lead, hide):
    """404 before "Choose a reason.": a hidden Lead reveals nothing (contracts "Order of
    checks": 404, 403, 409, then the reason)."""
    lead = make_lead(stage="New")
    hide("lead", ids=[lead.id])
    response = _act(client, headers, 40, lead.id, {})
    assert response.json() == NOT_FOUND


@pytest.mark.parametrize("number", [40, 41])
def test_40_41_keep_the_owner(client, db, headers, make_lead, make_user, number):
    """Neither action changes the owner, also when the owner is inactive."""
    inactive = make_user(full_name="Old Owner", is_active=False)
    lead = _lead_for(make_lead, number, owner=inactive)
    response = _act(client, headers, number, lead.id)
    assert response.status_code == 200, response.text
    assert response.json()["owner"] == {
        "id": inactive.id, "full_name": "Old Owner", "is_active": False
    }
    assert _saved(db, lead.id).owner_id == inactive.id


# ===========================================================================
# Phase 4 (T052): Convert, endpoints 42-44 (US2-16, US2-18, US6-5, US6-7, FR-023, FR-028;
# research.md §6, §9; corrections D and E)

VISIBLE_ACCOUNT = ("visible_records", None, "account")
VISIBLE_CONTACT = ("visible_records", None, "contact")
ACCOUNT_FROM_LIST = "Choose an Account from the list."
CONTACT_FROM_LIST = "Choose a Contact from the list."
OPPORTUNITY = {"name": "Kobe renewal", "expected_close_date": "2027-02-15"}
NEW_NEW = {"account_choice": "new", "contact_choice": "new", "opportunity": OPPORTUNITY}


@pytest.fixture
def hidden_account_calls(monkeypatch):
    """Record every call of permissions.hidden_account_named (it still answers for real)."""
    calls = []
    real = permissions.hidden_account_named

    def recording(db, user, name):
        calls.append(name)
        return real(db, user, name)

    monkeypatch.setattr(permissions, "hidden_account_named", recording)
    return calls


def _counts(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return tuple(
        db.scalar(select(func.count()).select_from(model))
        for model in (Account, Contact, Opportunity)
    )


def _page(client, headers, number, lead_id, account_id=None):
    path = f"/api/leads/{lead_id}/convert"
    if number == 43:
        path += "/contacts" + (f"?account_id={account_id}" if account_id is not None else "")
    return client.get(path, headers=headers)


def _convert(client, headers, lead_id, body=None):
    return client.post(
        f"/api/leads/{lead_id}/convert", json=NEW_NEW if body is None else body, headers=headers
    )


# 42 and 43


@pytest.mark.parametrize("number", [42, 43])
def test_42_43_calls_lead_then_edit_then_accounts(
    client, headers, make_lead, make_account, spy, hidden_account_calls, number
):
    lead = make_lead(company="Kobe")
    account = make_account(name="Kobe")
    spy.clear()
    response = _page(client, headers, number, lead.id, account.id)
    assert response.status_code == 200, response.text
    required = ("require", "edit", "lead")
    _assert_calls_include(spy, [VISIBLE_LEAD, required, VISIBLE_ACCOUNT])
    assert spy.index(VISIBLE_LEAD) < spy.index(required) < spy.index(VISIBLE_ACCOUNT)
    if number == 43:
        assert spy.index(required) < spy.index(VISIBLE_CONTACT)
        assert hidden_account_calls == []
    else:
        assert hidden_account_calls == ["Kobe"]


@pytest.mark.parametrize("number", [42, 43])
def test_42_43_without_edit_are_refused_and_read_nothing_else(
    client, headers, make_lead, make_account, make_contact, spy, refuse,
    hidden_account_calls, number,
):
    """US2-18, correction D: 403 with the message the Convert page shows, and no Account or
    Contact is read, and no hidden-Account question is asked, before the refusal."""
    lead = make_lead(company="Kobe")
    account = make_account(name="Kobe")
    make_contact(account=account, email=lead.email)
    refuse("lead", "edit")
    spy.clear()
    response = _page(client, headers, number, lead.id, account.id)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert VISIBLE_ACCOUNT not in spy
    assert VISIBLE_CONTACT not in spy
    assert hidden_account_calls == []


@pytest.mark.parametrize("number", [42, 43])
def test_42_43_refused_edit_comes_before_the_state(client, headers, make_lead, refuse, number):
    lead = make_lead(stage="Converted")
    refuse("lead", "edit")
    assert _page(client, headers, number, lead.id).json() == FORBIDDEN


@pytest.mark.parametrize("number", [42, 43, 44])
def test_42_43_44_hidden_lead_is_not_found(client, db, headers, make_lead, hide, number):
    lead = make_lead()
    hide("lead", ids=[lead.id])
    if number == 44:
        response = _convert(client, headers, lead.id)
    else:
        response = _page(client, headers, number, lead.id)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert _counts(db) == (0, 0, 0)
    assert _saved(db, lead.id).stage == "New"


@pytest.mark.parametrize(
    ("hidden", "visible", "expected"),
    [
        (["Kobe Steel Works"], [], True),
        ([], ["Kobe Steel Works"], False),
        (["ｋｏｂｅ  STEEL works"], ["Kobe Steel Works"], True),  # both: True, visible listed
        (["Kobe Steel"], [], False),  # another name
        ([], [], False),
    ],
)
def test_42_hidden_account_is_yes_or_no(
    client, headers, make_lead, make_account, hide, hidden, visible, expected
):
    """US2-16, FR-028: only yes / no; the hidden Account is never listed."""
    lead = make_lead(company="Kobe Steel Works")
    hidden_ids = [make_account(name=name).id for name in hidden]
    visible_ids = [make_account(name=name).id for name in visible]
    hide("account", ids=hidden_ids)
    body = _page(client, headers, 42, lead.id).json()
    assert body["hidden_account"] is expected
    assert [m["id"] for m in body["account_matches"]] == visible_ids
    assert [a["id"] for a in body["accounts"]] == visible_ids


def test_43_hidden_and_unknown_account_answer_as_without_account_id(
    client, headers, make_lead, make_account, make_contact, hide
):
    """Correction E: the answer for a hidden or an unknown account_id equals the one without
    account_id, and a visible Contact of the hidden Account with the Lead's email is in
    email_elsewhere with account null."""
    lead = make_lead(email="aiko@example.com")
    hidden = make_account(name="Hidden")
    in_hidden = make_contact(account=hidden, last_name="Tanaka", email="aiko@example.com")
    make_contact(account=hidden, last_name="Abe")
    hide("account", ids=[hidden.id])

    without = _page(client, headers, 43, lead.id).json()
    assert _page(client, headers, 43, lead.id, hidden.id).json() == without
    assert _page(client, headers, 43, lead.id, 999999).json() == without
    assert without == {
        "contacts": [],
        "email_elsewhere": [
            {"id": in_hidden.id, "first_name": None, "last_name": "Tanaka",
             "email": "aiko@example.com", "account": None}
        ],
    }


def test_43_hidden_contacts_are_left_out(client, headers, make_lead, make_account, make_contact, hide):
    lead = make_lead(first_name="Aiko", last_name="Tanaka", email="aiko@example.com")
    account = make_account()
    shown = make_contact(account=account, first_name="Aiko", last_name="Tanaka")
    hidden_match = make_contact(account=account, email="aiko@example.com")
    hidden_elsewhere = make_contact(email="aiko@example.com")
    hide("contact", ids=[hidden_match.id, hidden_elsewhere.id])
    body = _page(client, headers, 43, lead.id, account.id).json()
    assert [c["id"] for c in body["contacts"]] == [shown.id]
    assert body["email_elsewhere"] == []


# 44


@pytest.mark.parametrize(
    ("body", "expected_creates"),
    [
        (NEW_NEW, ["account", "contact", "opportunity"]),
        ({"account_choice": "new", "contact_choice": "new", "opportunity": None},
         ["account", "contact"]),
    ],
)
def test_44_calls_edit_then_create_for_each_new_kind(
    client, headers, make_lead, spy, body, expected_creates
):
    lead = make_lead()
    spy.clear()
    assert _convert(client, headers, lead.id, body).status_code == 200
    edit = ("require", "edit", "lead")
    creates = [("require", "create", kind) for kind in expected_creates]
    _assert_calls_include(spy, [VISIBLE_LEAD, edit, *creates])
    assert spy.index(VISIBLE_LEAD) < spy.index(edit) < min(spy.index(c) for c in creates)
    if body["opportunity"] is None:
        assert ("require", "create", "opportunity") not in spy


def test_44_existing_records_are_read_through_visible_records(
    client, headers, make_lead, make_account, make_contact, spy
):
    lead = make_lead()
    account = make_account()
    contact = make_contact(account=account)
    spy.clear()
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": account.id,
        "contact_choice": "existing", "contact_id": contact.id, "opportunity": None,
    })
    assert response.status_code == 200, response.text
    _assert_calls_include(spy, [VISIBLE_ACCOUNT, VISIBLE_CONTACT])
    # No create is asked for kinds that are not created.
    assert not [call for call in spy if call[:2] == ("require", "create")]


def test_44_refused_edit_saves_nothing(client, db, headers, make_lead, refuse):
    lead = make_lead()
    refuse("lead", "edit")
    response = _convert(client, headers, lead.id)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _counts(db) == (0, 0, 0)
    assert _saved(db, lead.id).stage == "New"


@pytest.mark.parametrize("kind", ["account", "contact", "opportunity"])
def test_44_refused_create_of_any_kind_saves_nothing(client, db, headers, make_lead, refuse, kind):
    """US6-5, FR-023: a refusal of any right refuses the whole conversion."""
    lead = make_lead()
    refuse(kind, "create")
    response = _convert(client, headers, lead.id)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _counts(db) == (0, 0, 0)
    assert _saved(db, lead.id).stage == "New"


def test_44_refused_create_comes_before_the_state(client, headers, make_lead, refuse):
    lead = make_lead(stage="Converted")
    refuse("contact", "create")
    assert _convert(client, headers, lead.id).json() == FORBIDDEN


@pytest.mark.parametrize("kind", ["account", "contact"])
def test_44_create_of_an_existing_kind_is_not_needed(
    client, db, headers, make_lead, make_account, make_contact, refuse, kind
):
    lead = make_lead()
    account = make_account()
    contact = make_contact(account=account)
    refuse(kind, "create")
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": account.id,
        "contact_choice": "existing", "contact_id": contact.id, "opportunity": OPPORTUNITY,
    })
    assert response.status_code == 200, response.text
    assert _counts(db) == (1, 1, 1)


def test_44_hidden_account_and_contact_are_refused(
    client, db, headers, make_lead, make_account, make_contact, hide
):
    """US6-7, FR-023: an existing Account or Contact the user may not see gives the same
    answer as one that does not exist."""
    lead = make_lead()
    account = make_account()
    contact = make_contact(account=account)

    hide("account", ids=[account.id])
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": account.id,
        "contact_choice": "new", "opportunity": OPPORTUNITY,
    })
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"account_id": ACCOUNT_FROM_LIST}

    hide("contact", ids=[contact.id])  # the Account is visible again
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": account.id,
        "contact_choice": "existing", "contact_id": contact.id, "opportunity": None,
    })
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"contact_id": CONTACT_FROM_LIST}
    assert _counts(db) == (1, 1, 0)
    assert _saved(db, lead.id).stage == "New"


def test_44_hidden_account_never_shows_which_contacts_belong_to_it(
    client, db, headers, make_lead, make_account, make_contact, hide
):
    """T076, security review S1 (research.md §4, contracts endpoint 44): when the chosen
    Account is hidden or unknown, a chosen existing Contact is always refused too. The answer
    for a visible Contact of the hidden Account equals the one for a Contact without an Account
    and the one for an unknown Account, so trying ids never shows where a Contact belongs."""
    lead = make_lead()
    account_a = make_account(name="Hidden A")
    contact_c = make_contact(account=account_a, last_name="Tanaka")  # visible, belongs to A
    contact_d = make_contact(last_name="Abe")  # visible, no Account
    hide("account", ids=[account_a.id])
    lead_before = {
        column.key: getattr(_saved(db, lead.id), column.key) for column in Lead.__table__.columns
    }
    counts_before = _counts(db)

    answers = []
    for account_id, contact_id in [
        (account_a.id, contact_c.id),
        (account_a.id, contact_d.id),
        (999999, contact_c.id),  # an Account id that does not exist
    ]:
        response = _convert(client, headers, lead.id, {
            "account_choice": "existing", "account_id": account_id,
            "contact_choice": "existing", "contact_id": contact_id, "opportunity": OPPORTUNITY,
        })
        assert response.status_code == 422, (account_id, contact_id, response.text)
        answers.append(response.json())

    assert answers[0]["error"]["fields"] == {
        "account_id": ACCOUNT_FROM_LIST,
        "contact_id": CONTACT_FROM_LIST,
    }
    assert answers[0] == answers[1] == answers[2]
    assert _counts(db) == counts_before
    lead_after = _saved(db, lead.id)
    assert {column.key: getattr(lead_after, column.key) for column in Lead.__table__.columns} == (
        lead_before
    )


def test_44_answer_hides_records_the_user_may_not_see(client, headers, make_lead, hide):
    """The answer's links follow visible_records (FR-022): a new record the user may not
    see (for example given to the Lead's owner, 005) is "Not available", without id or name."""
    lead = make_lead()
    hide("opportunity")
    response = _convert(client, headers, lead.id)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["converted_opportunity"] == {"available": False}
    assert body["converted_account"]["available"] is True
