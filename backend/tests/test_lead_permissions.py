"""Every Lead endpoint asks the central permission check (specs/004-leads US6-2..US6-6,
FR-029..FR-031, FR-033, SC-007; contracts/api.md endpoints 35-39, "Order of checks").

Phase 2 (T023): endpoints 35-39 with spy, refuse and hide, and the owner change (US6-2).
Phase 3 (T036) added 40 and 41 (both count as "edit", FR-010); phase 4 adds 42-44 (T052). The fixtures spy, refuse and hide (conftest.py) replace
permissions.can / require / visible_records to record the calls, refuse an action or hide
records. This works because the app calls them through the module (`permissions.require`).
Every time comes from the `clock` fixture.
"""

import pytest
from sqlalchemy import func, select

from app.models import Lead

FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
OWNER_MESSAGE = "Choose an active user as owner."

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
    assert response.json()["owner"] == {"id": ken.id, "full_name": "Ken Mori"}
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
    assert response.json()["owner"] == {"id": inactive.id, "full_name": "Old Owner"}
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
    assert response.json()["owner"] == {"id": inactive.id, "full_name": "Old Owner"}
    assert _saved(db, lead.id).owner_id == inactive.id
